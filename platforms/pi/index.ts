import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

const prompt = (role: string) =>
  readFileSync(new URL(`./${role}.md`, import.meta.url), "utf8");
const tool = "dispatch_delegate";
const inspect = ["read", "grep", "find", "ls"];
const implement = [...inspect, "edit", "write", "bash", "powershell"];
type Worker = { model: string; file: string; role: string };

// A child uses its own Pi transcript. Only the final assistant text crosses back.
async function run(
  worker: Worker,
  brief: string,
  cwd: string,
  tools: string[],
  signal?: AbortSignal,
) {
  if (signal?.aborted) throw new Error("Dispatch cancelled");
  const args = [
    "--mode",
    "json",
    "-p",
    "--offline",
    "--session",
    worker.file,
    "--model",
    worker.model,
    "--tools",
    tools.join(","),
    "--append-system-prompt",
    prompt(worker.role),
  ];
  const script = process.argv[1];
  if (
    script &&
    existsSync(script) &&
    /^(node|bun)(\.exe)?$/i.test(process.execPath.split(/[\\/]/).pop()!)
  ) {
    args.unshift(script);
  }
  const child = spawn(process.execPath, args, {
    cwd,
    env: { ...process.env, DISPATCH_PI_CHILD: "1" },
    stdio: ["pipe", "pipe", "pipe"],
  });
  const finished = new Promise<number | null>((resolve, reject) => {
    child.on("error", reject);
    child.on("close", resolve);
  });
  let last:
    | {
        provider: string;
        model: string;
        stopReason: string;
        content: { type: string; text?: string }[];
      }
    | undefined;
  // Do not feed provider diagnostics or unrelated extension logs into the chat.
  child.stderr.resume();
  const lines = createInterface({ input: child.stdout });
  lines.on("line", (line) => {
    try {
      const event = JSON.parse(line);
      if (event.type === "message_end" && event.message.role === "assistant")
        last = event.message;
    } catch {
      /* Ignore non-event output from host extensions. */
    }
  });
  let killTimer: ReturnType<typeof setTimeout> | undefined;
  const cancel = () => {
    child.kill("SIGTERM");
    killTimer = setTimeout(() => child.kill("SIGKILL"), 5000);
  };
  signal?.addEventListener("abort", cancel, { once: true });
  child.stdin.on("error", () => {}); // A failed CLI may exit before reading stdin.
  child.stdin.end("Dispatch assignment\n" + brief);
  try {
    const code = await finished;
    if (signal?.aborted)
      throw new Error(
        "Dispatch interrupted. Inspect partial changes before retrying.",
      );
    if (
      code !== 0 ||
      !last ||
      ["aborted", "error", "length", "toolUse"].includes(last.stopReason)
    ) {
      throw new Error(
        `Incomplete Pi worker result (exit ${code}, ${last?.stopReason ?? "no report"}). Inspect partial state.`,
      );
    }
    if (worker.model !== last.provider + "/" + last.model)
      throw new Error("Unexpected worker model. Inspect state.");
    const result = last.content
      .filter((v) => v.type === "text")
      .map((v) => v.text)
      .join("\n");
    if (!result.trim()) throw new Error("Worker returned no report");
    return result.length <= 12000
      ? result
      : result.slice(0, 12000) +
          "\n[Report truncated. Request focused evidence.]";
  } finally {
    signal?.removeEventListener("abort", cancel);
    clearTimeout(killTimer);
    lines.close();
  }
}

export default function dispatch(pi: ExtensionAPI) {
  if (process.env.DISPATCH_PI_CHILD) return;
  let active = false;
  let busy = false;
  let directory: string | undefined;
  let models: string[] = [];
  const workers = new Map<string, Worker>();
  const cleanup = () => {
    workers.clear();
    if (directory) rmSync(directory, { recursive: true, force: true });
    directory = undefined;
  };
  pi.on("session_shutdown", cleanup);
  pi.on("before_agent_start", async (event, ctx) => {
    const first = event.prompt.trim().split("\n")[0].trim();
    if (/^dispatch off\.?$/i.test(first)) {
      active = false;
      if (!busy) cleanup();
      return;
    }
    if (/^dispatch on(?:\.\s|\.?$)/i.test(first)) active = true;
    if (!active) return;
    const configured = process.env.DISPATCH_MODELS?.split(",")
      .map((x) => x.trim())
      .filter(Boolean);
    const allowed = new Set(
      (ctx.scopedModels.length
        ? ctx.scopedModels.map((x) => x.model)
        : ctx.modelRegistry.getAvailable()
      ).map((m) => m.provider + "/" + m.id),
    );
    const requested = configured?.length
      ? configured
      : ctx.model
        ? [ctx.model.provider + "/" + ctx.model.id]
        : [];
    models = [...new Set(requested)].filter((m) => allowed.has(m));
    const unavailable = requested.filter((m) => !allowed.has(m));
    return {
      systemPrompt:
        event.systemPrompt +
        "\n\n" +
        prompt("manager") +
        "\nAvailable worker order: " +
        (models.join(" → ") || "none, report blocked") +
        "\nUnavailable models: " +
        (unavailable.join(", ") || "none") +
        (configured?.length
          ? ""
          : "\nOnly the current model is configured. Obtain approval for its use."),
    };
  });
  pi.on("tool_call", async (event) => {
    if (active && event.toolName !== tool)
      return { block: true, reason: "Dispatch manager must delegate." };
  });
  pi.registerTool({
    name: tool,
    label: "Dispatch",
    description:
      "Only in Dispatch mode. Start a Pi worker or verifier, or resume a writer for a correction.",
    parameters: Type.Object({
      role: Type.String({ description: "worker or verifier" }),
      model: Type.String({
        description: "Exact provider/model from the approved order",
      }),
      brief: Type.String(),
      workerId: Type.Optional(
        Type.String({ description: "Only for a same-worker follow-up" }),
      ),
    }),
    async execute(_id, { role, model, brief, workerId }, signal, _update, ctx) {
      if (!active || busy)
        throw new Error("Dispatch is off or a worker is still active");
      if (
        !models.includes(model) ||
        !["worker", "verifier"].includes(role) ||
        !brief.trim()
      ) {
        throw new Error("Invalid role, model or brief");
      }
      const tools = (role === "worker" ? implement : inspect).filter((t) =>
        pi.getActiveTools().includes(t),
      );
      if (!tools.length) throw new Error("No eligible Pi tools enabled");
      const id = workerId ?? randomUUID();
      let worker = workers.get(id);
      if (workerId !== undefined) {
        if (
          !worker ||
          worker.model !== model ||
          role !== "worker" ||
          !existsSync(worker.file)
        ) {
          throw new Error(
            "Unknown worker or changed route. Reconcile state before a new assignment.",
          );
        }
      } else {
        directory ??= mkdtempSync(join(tmpdir(), "dispatch-pi-"));
        worker = { model, role, file: join(directory, id + ".jsonl") };
        if (role === "worker") workers.set(id, worker);
      }
      busy = true;
      try {
        const report = await run(worker, brief, ctx.cwd, tools, signal);
        const details = { workerId: id, role, model };
        return {
          content: [
            { type: "text", text: JSON.stringify(details) + "\n" + report },
          ],
          details,
        };
      } finally {
        busy = false;
      }
    },
  });
}

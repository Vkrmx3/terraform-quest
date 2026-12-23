// This is an admitting subset, not an HCL evaluator. Unknown syntax never passes.
export type Rule = {
  resource: { resource_type: string; count: number; attributes: { bucket?: string; tags?: Record<string, string> }; bindings?: Record<string, string> };
  output?: { name: string; resource_type: string; attribute: string };
};
type Value = { kind: "string" | "number" | "bool" | "ref"; text: string } |
  { kind: "map"; entries: Map<string, Value> } | { kind: "list"; items: Value[] };
type Block = { kind: string; labels: string[]; attrs: Map<string, Value> };
type Token = { kind: string; text: string; line: number };
const ident = /^[A-Za-z_][A-Za-z0-9_-]*$/;
const fail = (message: string): never => { throw new Error(message); };

function lex(source: string): Token[] {
  if (/[^\t\n\x20-\x7e]/.test(source)) fail("Use plain ASCII text in static mode. Other input needs the full checker.");
  const re = /[ \t]+|\n|(?:#|\/\/)[^\n]*|\/\*[\s\S]*?\*\/|"(?:[^"\\\n]|\\.)*"|[A-Za-z_][A-Za-z0-9_-]*|-?(?:0|[1-9]\d*)(?:\.\d+)?|[{}[\]=:,.]/gy;
  const result: Token[] = [];
  let line = 1, start = 0, lineStart = 0;
  while (start < source.length) {
    re.lastIndex = start;
    const m = re.exec(source);
    if (!m) fail(`Line ${line}: unexpected character or unfinished string. Expressions and heredocs need the full checker.`);
    const text = m![0], end = re.lastIndex;
    if (text.startsWith("/*")) {
      if (text.includes("\n") || source.slice(lineStart, start).trim() || !/^[ \t]*(?:\n|$)/.test(source.slice(end)))
        fail(`Line ${line}: put a block comment on its own line, or use # for a line comment.`);
    } else if (text.startsWith("#") || text.startsWith("//")) {
      if (end === source.length) fail(`Line ${line}: finish the comment with a newline.`);
    } else if (!/^[ \t]/.test(text)) {
      let kind = text;
      if (text[0] === '"') {
        if (/\\|\$\{|%\{|\t/.test(text)) fail(`Line ${line}: use a plain literal string; templates and escapes need the full checker.`);
        kind = "string";
      } else if (ident.test(text)) kind = "name";
      else if (/^-?\d/.test(text)) kind = "number";
      result.push({ kind, text: kind === "string" ? text.slice(1, -1) : text, line });
      if (text === "\n") { line++; lineStart = end; }
    }
    if (result.length > 4096) fail("This blueprint is too complex for the structural checker.");
    start = end;
  }
  result.push({ kind: "end", text: "", line });
  return result;
}

function parse(source: string): Block[] {
  const tokens = lex(source); let i = 0;
  const peek = () => tokens[i], at = (kind: string) => peek().kind === kind;
  const want = (kind: string) => at(kind) ? tokens[i++] : fail(`Line ${peek().line}: expected ${kind === "\n" ? "a new line" : kind}.`);
  const lines = () => { while (at("\n")) i++; };
  function value(depth = 0): Value {
    if (depth > 12) fail("Too many nested values for the structural checker.");
    if (at("string") || at("number")) {
      const t = tokens[i++]; return { kind: t.kind as "string" | "number", text: t.text };
    }
    if (at("name")) {
      let text = tokens[i++].text;
      if (text === "true" || text === "false") return { kind: "bool", text };
      while (at(".")) { i++; text += "." + want("name").text; }
      return { kind: "ref", text };
    }
    if (at("{")) {
      i++; lines(); const entries = new Map<string, Value>();
      while (!at("}")) {
        const key = at("string") ? tokens[i++].text : want("name").text;
        if (entries.has(key)) fail(`Duplicate map key: ${key}.`);
        if (at(":")) i++; else want("=");
        entries.set(key, value(depth + 1));
        if (at(",")) i++; else if (!at("}")) want("\n");
        lines();
      }
      i++; return { kind: "map", entries };
    }
    if (at("[")) {
      i++; lines(); const items: Value[] = [];
      while (!at("]")) {
        items.push(value(depth + 1)); lines();
        if (!at("]")) want(",");
        lines();
      }
      i++; return { kind: "list", items };
    }
    return fail(`Line ${peek().line}: expected a literal, a direct reference, a list or a map.`);
  }
  const blocks: Block[] = [];
  lines();
  while (!at("end")) {
    const kind = want("name").text, labels: string[] = [], attrs = new Map<string, Value>();
    while (at("string")) labels.push(tokens[i++].text);
    const opening = want("{"), compact = !at("\n");
    lines();
    while (!at("}")) {
      const name = want("name").text;
      if (attrs.has(name)) fail(`Duplicate argument: ${name}.`);
      want("="); attrs.set(name, value());
      if (compact) {
        if (!at("}") || peek().line !== opening.line) fail("A single-line block must close immediately after its one argument.");
      } else { want("\n"); lines(); }
    }
    i++; blocks.push({ kind, labels, attrs });
    if (!at("end")) want("\n");
    lines();
  }
  return blocks;
}

function distance(a: string, b: string) {
  let row = [...Array(b.length + 1).keys()];
  for (let i = 0; i < a.length; i++) {
    const next = [i + 1];
    for (let j = 0; j < b.length; j++) next.push(Math.min(next[j] + 1, row[j + 1] + 1, row[j] + Number(a[i] !== b[j])));
    row = next;
  }
  return row[b.length];
}
function allowed(block: Block, names: string[]) {
  for (const key of block.attrs.keys()) if (!names.includes(key)) {
    const near = key.length < 48 && names.map(n => [n, distance(key, n)] as const).sort((a, b) => a[1] - b[1])[0];
    fail(`Unknown ${block.kind} argument "${key}".${near && near[1] <= 2 ? ` Did you mean "${near[0]}"?` : ""}`);
  }
}
function plain(v: Value | undefined, kind: "string" | "ref" | "bool") { return v?.kind === kind ? v.text : undefined; }
function label(s: string) { return /^[A-Za-z_][A-Za-z0-9_-]{0,63}$/.test(s) && !["for", "in", "if", "true", "false", "null", "for_each"].includes(s); }
function tags(v: Value | undefined, expected: Record<string, string>) {
  if (v?.kind !== "map") return fail("Use a literal map of tag strings.");
  for (const [k, item] of v.entries) if (!label(k) || !/^[ A-Za-z0-9_.-]{1,128}$/.test(plain(item, "string") ?? ""))
    fail("Use plain tag names and short literal string values in static mode.");
  for (const [k, text] of Object.entries(expected)) if (plain(v.entries.get(k), "string") !== text)
    fail(`The ${k} tag does not match the field order.`);
}

export function structuralCheck(rule: Rule | undefined, files: Record<string, string>) {
  try {
    if (!rule) fail("This level needs the real Terraform checker.");
    if (Object.keys(files).length !== 1 || typeof files["main.tf"] !== "string") fail("Static mode checks a single main.tf file.");
    const raw = files["main.tf"];
    if (raw.length + 7 > 100_000 || new TextEncoder().encode(raw).length + 7 > 100_000) fail("Submission exceeds 100,000 bytes.");
    if (/(?<![A-Za-z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Za-z0-9])|(?<![A-Za-z0-9/+])[A-Za-z0-9/+=]{40}(?![A-Za-z0-9/+])/.test(raw))
      fail("Remove the credential-shaped text. The quest supplies its provider.");
    const blocks = parse(raw.replaceAll("\r\n", "\n")), { resource, output } = rule!;
    const named = (kind: string) => blocks.filter(b => b.kind === kind);
    const bucket = named("resource")[0];
    if (named("resource").length !== resource.count || !bucket || bucket.labels.length !== 2 ||
        bucket.labels[0] !== resource.resource_type || !label(bucket.labels[1])) fail(`Declare exactly one ${resource.resource_type} with a local name.`);
    const attrs = resource.attributes, binding = resource.bindings;
    allowed(bucket, [...new Set([...Object.keys(attrs), ...Object.keys(binding ?? {}), "tags"])]);
    if (!binding || !output) {
      if (blocks.length !== 1 || plain(bucket.attrs.get("bucket"), "string") !== attrs.bucket)
        fail("Use one bucket with the literal name in the field order. Other declarations or expressions need the full checker.");
      if (bucket.attrs.has("tags")) tags(bucket.attrs.get("tags"), {});
    } else {
      if (blocks.length !== 4 || ["variable", "locals", "output"].some(k => named(k).length !== 1))
        fail("Use one variable, one locals block, one bucket and one output.");
      const [variable] = named("variable"), [locals] = named("locals"), [result] = named("output");
      if (variable.labels.length !== 1 || `var.${variable.labels[0]}` !== binding.bucket ||
          plain(bucket.attrs.get("bucket"), "ref") !== binding.bucket) fail(`Set bucket directly from the declared ${binding.bucket} input.`);
      allowed(variable, ["type", "default", "description", "sensitive"]); allowed(result, ["value", "description", "sensitive"]);
      if (variable.attrs.has("type") && plain(variable.attrs.get("type"), "ref") !== "string") fail("Use the string input type.");
      for (const b of [variable, result]) {
        if (b.attrs.has("sensitive") && plain(b.attrs.get("sensitive"), "bool") !== "false") fail("Sensitive values need the full checker.");
        for (const k of ["description", "default"]) if (b.attrs.has(k) && plain(b.attrs.get(k), "string") === undefined) fail(`Use a literal string for ${k}.`);
      }
      const local = [...locals.attrs.keys()][0];
      if (locals.labels.length || locals.attrs.size !== 1 || !label(local) || plain(bucket.attrs.get("tags"), "ref") !== `local.${local}`)
        fail("Set tags directly from the map declared in your locals block.");
      tags(locals.attrs.get(local), attrs.tags!);
      if (result.labels.length !== 1 || result.labels[0] !== output.name ||
          plain(result.attrs.get("value"), "ref") !== `${output.resource_type}.${bucket.labels[1]}.${output.attribute}`)
        fail(`Return the bucket's .${output.attribute} directly from output "${output.name}".`);
    }
    return { passed: true, message: "The declarations match the field order. Terraform did not run." };
  } catch (e) { return { passed: false, message: e instanceof Error ? e.message : "The structural check could not read this blueprint." }; }
}

declare module "virtual:quest-content" {
  type Note = { title: string; concepts: string[]; card: string; story?: string; goal?: string; starter?: string; hints?: string[] };
  const content: {
    notes: Record<import("./save").Region, Note>;
    rules: Partial<Record<import("./save").Region, import("./structural").Rule>>;
  };
  export default content;
}

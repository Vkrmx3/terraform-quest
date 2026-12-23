import { defaultKeymap, history, historyKeymap } from "@codemirror/commands";
import { HighlightStyle, StreamLanguage, syntaxHighlighting } from "@codemirror/language";
import { tags } from "@lezer/highlight";
import { Compartment, EditorState } from "@codemirror/state";
import { EditorView, keymap, lineNumbers } from "@codemirror/view";

// Highlighting only. The checker parses HCL; the editor never interprets it.
const hcl = StreamLanguage.define({
  startState: () => ({ block: false, quoted: false, end: "" }),
  token(stream, state) {
    if (state.end) {
      if (stream.sol() && stream.string.trim() === state.end) state.end = "";
      stream.skipToEnd(); return "string";
    }
    if (state.block || (!state.quoted && stream.match("/*"))) {
      state.block = !stream.skipTo("*/");
      if (state.block) stream.skipToEnd(); else stream.match("*/");
      return "comment";
    }
    if (state.quoted || stream.eat('"')) {
      state.quoted = true;
      while (!stream.eol()) {
        const c = stream.next();
        if (c === "\\") stream.next();
        else if (c === '"') { state.quoted = false; break; }
      }
      return "string";
    }
    if (stream.match(/^(#|\/\/)/)) { stream.skipToEnd(); return "comment"; }
    const doc = stream.match(/^<<-?([A-Za-z_][\w-]*)/);
    if (Array.isArray(doc)) { state.end = doc[1]; return "string"; }
    if (stream.match(/^(resource|variable|output|locals|provider|terraform|module|for|in|if)\b/)) return "keyword";
    if (stream.match(/^(true|false|null)\b/)) return "atom";
    if (stream.match(/^\d+(?:\.\d+)?/)) return "number";
    if (stream.match(/^[\w-]+/)) return "variableName";
    stream.next(); return null;
  },
});
export function makeEditor(parent: HTMLElement, doc: string, update: (code: string) => void) {
  const lock = new Compartment();
  const permissions = (busy: boolean) => [EditorState.readOnly.of(busy), EditorView.editable.of(!busy)];
  const view = new EditorView({
    parent, doc,
    extensions: [
      hcl, syntaxHighlighting(HighlightStyle.define([
        { tag: tags.keyword, color: "#752461" }, { tag: tags.string, color: "#7d341b" },
        { tag: tags.comment, color: "#405e4e" }, { tag: [tags.atom, tags.number], color: "#194c72" },
      ])), lineNumbers(), history(), EditorView.lineWrapping,
      keymap.of([...defaultKeymap, ...historyKeymap]), lock.of(permissions(false)),
      EditorView.contentAttributes.of({ "aria-label": "Terraform code", spellcheck: "false" }),
      EditorView.updateListener.of(change => { if (change.docChanged) update(change.state.doc.toString()); }),
    ],
  });
  return {
    text: () => view.state.doc.toString(),
    set: (value: string) => view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: value } }),
    busy: (b: boolean) => view.dispatch({ effects: lock.reconfigure(permissions(b)) }),
    destroy: () => view.destroy(),
  };
}

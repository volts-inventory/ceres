import { useMemo } from "react";
import { marked } from "marked";
import DOMPurify from "dompurify";

// Agents write the markdown shown here, so it is always sanitized: no scripts, no handlers,
// no forms, links only to http(s) or this site.
DOMPurify.addHook("afterSanitizeAttributes", (node) => {
  if (node.tagName === "A") {
    const href = node.getAttribute("href") || "";
    if (!/^(https?:|\/|#)/i.test(href)) node.removeAttribute("href");
    node.setAttribute("rel", "noopener noreferrer");
    node.setAttribute("target", "_blank");
  }
});

export function renderMd(text: string): string {
  const html = marked.parse(text, { async: false, gfm: true, breaks: false }) as string;
  return DOMPurify.sanitize(html, { FORBID_TAGS: ["style", "form", "input", "button", "iframe", "img"], FORBID_ATTR: ["style"] });
}

export function Markdown({ text, className }: { text: string; className?: string }) {
  const html = useMemo(() => renderMd(text || ""), [text]);
  return <div className={`md ${className || ""}`} dangerouslySetInnerHTML={{ __html: html }} />;
}

/** Split YAML front matter off a markdown document. */
export function splitFront(text: string): { front: string; body: string } {
  const m = /^---\s*\n([\s\S]*?)\n---\s*\n?/.exec(text);
  return m ? { front: m[1], body: text.slice(m[0].length) } : { front: "", body: text };
}

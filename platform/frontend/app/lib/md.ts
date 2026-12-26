// Minimal markdown → HTML converter for lesson content.
// Handles: h2-h4, paragraphs, code fences, inline code, bold, italic, links, lists, tables.

function escHtml(str: string): string {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// Links are limited to http(s) and paths inside the app.
function link(_: string, text: string, url: string): string {
  if (!/^(https?:\/\/|\/(?![\/\\]))/.test(url)) return text;
  const external = url.startsWith("http");
  return `<a href="${url}"${external ? ' target="_blank" rel="noopener noreferrer"' : ""}>${text}</a>`;
}

function inlineMd(text: string): string {
  // Code spans are lifted out first so emphasis markers inside them stay literal.
  const code: string[] = [];
  const stashed = escHtml(text).replace(/`([^`]+)`/g, (_, inner) => {
    code.push(`<code>${inner}</code>`);
    return `\u0000${code.length - 1}\u0000`;
  });
  return stashed
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\*([^*\s][^*]*)\*/g, "<em>$1</em>")
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, link)
    .replace(/\u0000(\d+)\u0000/g, (_, i) => code[Number(i)]);
}

function tableRow(line: string): string[] {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
}

export function mdToHtml(md: string): string {
  const lines = md.split("\n");
  const out: string[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    if (line.startsWith("```")) {
      const fence: string[] = [];
      i++;
      while (i < lines.length && !lines[i].startsWith("```")) {
        fence.push(escHtml(lines[i]));
        i++;
      }
      out.push(`<pre><code>${fence.join("\n")}</code></pre>`);
      i++;
      continue;
    }

    const heading = line.match(/^(#{2,4}) (.+)/);
    if (heading) {
      const level = heading[1].length;
      out.push(`<h${level}>${inlineMd(heading[2])}</h${level}>`);
      i++;
      continue;
    }

    if (line.trim().startsWith("|") && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1] ?? "")) {
      const head = tableRow(line);
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        rows.push(tableRow(lines[i]));
        i++;
      }
      out.push(
        `<div class="md-table"><table><thead><tr>${head.map((c) => `<th>${inlineMd(c)}</th>`).join("")}</tr></thead>` +
          `<tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${inlineMd(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`,
      );
      continue;
    }

    const bullet = /^- /;
    const numbered = /^\d+\. /;
    for (const [marker, tag] of [[bullet, "ul"], [numbered, "ol"]] as const) {
      if (!marker.test(line)) continue;
      const items: string[] = [];
      while (i < lines.length && marker.test(lines[i])) {
        items.push(`<li>${inlineMd(lines[i].replace(marker, ""))}</li>`);
        i++;
      }
      out.push(`<${tag}>${items.join("")}</${tag}>`);
    }
    if (bullet.test(line) || numbered.test(line)) continue;

    if (!line.trim()) { i++; continue; }

    const para: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !lines[i].startsWith("#") &&
      !bullet.test(lines[i]) &&
      !numbered.test(lines[i]) &&
      !lines[i].startsWith("```") &&
      !lines[i].trim().startsWith("|")
    ) {
      para.push(lines[i]);
      i++;
    }
    if (para.length) out.push(`<p>${inlineMd(para.join(" "))}</p>`);
    else i++;
  }

  return out.join("\n");
}

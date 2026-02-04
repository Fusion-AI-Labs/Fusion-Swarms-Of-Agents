/**
 * Neon Syntax Highlighting — shared ES module
 * Reusable tokenize-then-wrap highlighter for code blocks.
 */

export function escHtml(s) {
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#x27;");
}

/**
 * Highlight a single line of already-escaped HTML.
 * Uses placeholder tokens so inner spans never collide with later regexes.
 */
export function highlightLine(line, lang) {
  const tokens = [];
  const ph = (cls, text) => {
    const idx = tokens.length;
    tokens.push(`<span class="neon-${cls}">${text}</span>`);
    return `\x00T${idx}\x00`;
  };

  // 1. Comments
  line = line.replace(/(\/\/.*$|#.*$)/g, (m) => ph("comment", m));

  // 2. Strings (escaped entities &quot; and &#x27; plus raw quotes)
  line = line.replace(/(&quot;[\s\S]*?&quot;|&#x27;[\s\S]*?&#x27;|"[^"]*?"|'[^']*?')/g, (m) => ph("string", m));

  // 3. Template literals
  line = line.replace(/(`[^`]*?`)/g, (m) => ph("string", m));

  // 4. Decorators / attributes
  line = line.replace(/(^|\s)(@\w+)/g, (m, pre, dec) => pre + ph("decorator", dec));

  // 5. Keywords
  line = line.replace(/\b(import|from|export|default|const|let|var|function|async|await|return|if|else|for|while|do|switch|case|break|continue|try|catch|finally|throw|new|class|extends|super|this|typeof|instanceof|in|of|yield|delete|void|static|get|set|def|fn|pub|mod|use|struct|enum|impl|trait|match|loop|mut|ref|self|crate|where|type|interface|as|is|not|and|or|True|False|None|with|elif|except|raise|pass|lambda|global|nonlocal)\b/g, (m) => ph("keyword", m));

  // 6. Built-in types / special values
  line = line.replace(/\b(String|str|int|float|bool|Vec|Option|Result|Some|Ok|Err|true|false|null|undefined|NaN|Infinity|console|window|document|Math|Array|Object|Promise|Map|Set|Error)\b/g, (m) => ph("type", m));

  // 7. Function calls
  line = line.replace(/\b([a-zA-Z_]\w*)\s*\(/g, (m, name) => ph("func", name) + "(");

  // 8. Numbers
  line = line.replace(/\b(\d+\.?\d*)\b/g, (m) => ph("number", m));

  // 9. Operators
  line = line.replace(/(=&gt;|&lt;=|&gt;=|===|!==|==|!=|&amp;&amp;|\|\||=&gt;|\+\+|--|\.\.\.|\.\.|::|-&gt;)/g, (m) => ph("operator", m));

  // Restore placeholders
  line = line.replace(/\x00T(\d+)\x00/g, (_, idx) => tokens[+idx]);

  return line;
}

/**
 * Highlight a multi-line code string.
 * Accepts raw (unescaped) code — escapes internally.
 */
export function highlightCode(code, lang) {
  const esc = escHtml(code);
  const lines = esc.split("\n");
  return lines.map(line => highlightLine(line, lang)).join("\n");
}

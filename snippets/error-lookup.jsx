// Error code lookup for the API reference. Searches the rows that scripts/build-error-lookup.py
// reads from the channel error pages. Runs in the reader's browser; nothing is sent.
// Mintlify snippets must use arrow functions; hooks are provided by the platform.
// Helpers live inside the component: the local preview (mint dev) only brings a snippet's exports
// into the page, so a top-level helper is undefined there and the lookup fails to render.

export const ErrorLookup = ({ rows = [] }) => {
  const EL_MAX = 50;
  const elNorm = (s) => String(s || "").toLowerCase().replace(/\s+/g, " ").trim();
  // Each channel label takes that channel's colours from the design system, as in the product.
  // Verify sends over several channels, so it gets the neutral colours.
  const EL_CHANNEL_CLASS = {
    "SMS, India": "ox-el-channel ox-el-channel--sms",
    "SMS, international": "ox-el-channel ox-el-channel--sms",
    "WhatsApp": "ox-el-channel ox-el-channel--whatsapp",
    "RCS": "ox-el-channel ox-el-channel--rcs",
    "Truecaller": "ox-el-channel ox-el-channel--truecaller",
  };
  const elChannelClass = (c) => EL_CHANNEL_CLASS[c] || "ox-el-channel ox-el-channel--neutral";
  const [query, setQuery] = useState("");
  const [channel, setChannel] = useState("All channels");

  const channels = useMemo(() => {
    const seen = [];
    rows.forEach((r) => { if (!seen.includes(r.channel)) seen.push(r.channel); });
    return ["All channels", ...seen];
  }, [rows]);

  const results = useMemo(() => {
    const q = elNorm(query);
    if (!q) return [];
    const inChannel = rows.filter((r) => channel === "All channels" || r.channel === channel);
    const exact = [], starts = [], text = [];
    inChannel.forEach((r) => {
      const code = elNorm(r.code);
      const codes = code.split(/\s*[\/,]\s*/);
      if (code === q || codes.includes(q)) exact.push(r);
      else if (codes.some((c) => c.startsWith(q))) starts.push(r);
      else if (q.length > 2 && elNorm(r.fields.map((f) => f[1]).join(" ") + " " + r.section).includes(q)) text.push(r);
    });
    return [...exact, ...starts, ...text];
  }, [rows, query, channel]);

  return (
    <div className="ox-el not-prose">
      <div className="ox-el-controls">
        <label className="ox-el-field ox-el-field--grow">
          <span>Error code or words from the message</span>
          <input
            type="search"
            value={query}
            placeholder="For example 131, 470 or opted out"
            onChange={(e) => setQuery(e.target.value)}
            autoComplete="off"
            spellCheck={false}
          />
        </label>
        <label className="ox-el-field">
          <span>Channel</span>
          <select value={channel} onChange={(e) => setChannel(e.target.value)}>
            {channels.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
      </div>

      <p className="ox-el-count" aria-live="polite">
        {!query.trim()
          ? `${rows.length} codes from the ${channels.length - 1} channel error pages.`
          : results.length === 0
            ? "No code matches. Check the channel, or search for words from the error message."
            : results.length > EL_MAX
              ? `${results.length} matches. Showing the first ${EL_MAX}; add more of the code or pick a channel.`
              : `${results.length} ${results.length === 1 ? "match" : "matches"}.`}
      </p>

      <ul className="ox-el-results">
        {results.slice(0, EL_MAX).map((r, i) => (
          <li key={`${r.page}-${r.code}-${i}`} className="ox-el-card">
            <div className="ox-el-head">
              <code className="ox-el-code">{r.code}</code>
              <span className={elChannelClass(r.channel)}>{r.channel}</span>
              <span className="ox-el-section">{r.section}</span>
            </div>
            <dl className="ox-el-fields">
              {r.fields.map(([k, v]) => (
                <div key={k}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
            <a className="ox-el-link" href={r.page}>Open the {r.channel} error page</a>
          </li>
        ))}
      </ul>
    </div>
  );
};

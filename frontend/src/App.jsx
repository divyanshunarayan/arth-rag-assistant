import { useEffect, useRef, useState } from "react";

const SAMPLES = [
  "What is the minimum FD deposit?",
  "What is the loan foreclosure charge?",
  "Which documents are accepted for KYC?",
  "Does FinBase offer a 30-year home loan?",
];

const CSS = `
body { margin: 0; font-family: system-ui, sans-serif; background: #f4f6f8; color: #17202a; }
main { max-width: 720px; margin: 0 auto; padding: 16px; }
header { display: flex; justify-content: space-between; align-items: center; }
.msg { padding: 10px 14px; border-radius: 10px; margin: 8px 0; white-space: pre-wrap; }
.user { background: #0b5cab; color: white; margin-left: 15%; }
.bot { background: white; margin-right: 8%; }
.warn { background: #fff4d6; }
.src { font-size: 12px; color: #52606d; margin-top: 8px; }
form { display: flex; gap: 8px; position: sticky; bottom: 0; background: #f4f6f8; padding: 10px 0; }
input { flex: 1; padding: 10px; border: 1px solid #c5ced6; border-radius: 8px; }
button { padding: 8px 14px; border: 1px solid #0b5cab; border-radius: 8px; background: white; color: #0b5cab; cursor: pointer; }
button:disabled { opacity: 0.5; }
.samples { display: flex; flex-wrap: wrap; gap: 8px; }
`;

export default function App() {
  const [turns, setTurns] = useState([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef(null);

  useEffect(() => {
  end.current?.scrollIntoView({ behavior: "smooth" });
}, [turns]);
  async function ask(question) {
    question = question.trim();
    if (!question || busy) return;
    const history = turns
      .filter((t) => t.reply && !t.error)
      .slice(-3)
      .map((t) => ({ question: t.question, answer: t.reply.answer }));
    setText("");
    setBusy(true);
    setTurns((all) => [...all, { question }]);
    let result;
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, history }),
      });
      if (!res.ok) throw new Error();
      result = { reply: await res.json() };
    } catch {
      result = { error: "Something went wrong. Please try again." };
    }
    setTurns((all) => [...all.slice(0, -1), { question, ...result }]);
    setBusy(false);
  }

  return (
    <main>
      <style>{CSS}</style>
      <header>
        <h2>FinBase Support</h2>
        <button onClick={() => setTurns([])} disabled={busy}>New chat</button>
      </header>

      {turns.length === 0 && (
        <div className="samples">
          {SAMPLES.map((q) => (
            <button key={q} onClick={() => ask(q)}>{q}</button>
          ))}
        </div>
      )}

      {turns.map((t, i) => (
        <div key={i}>
          <div className="msg user">{t.question}</div>
          {t.error && <div className="msg bot warn">{t.error}</div>}
          {!t.reply && !t.error && <div className="msg bot">Searching the policies…</div>}
          {t.reply && (
            <div className={"msg bot" + (t.reply.grounded ? "" : " warn")}>
              {t.reply.answer}
              {t.reply.sources.map((s, n) => (
                <div className="src" key={n}>
                  {s.document}, page {s.page_start}
                  {s.page_end !== s.page_start && `–${s.page_end}`}: {s.section}
                </div>
              ))}
            </div>
          )}
        </div>
      ))}
      <div ref={end} />

      <form onSubmit={(e) => { e.preventDefault(); ask(text); }}>
        <input value={text} maxLength={500} onChange={(e) => setText(e.target.value)}
          placeholder="Ask about FinBase products…" />
        <button disabled={busy || !text.trim()}>Send</button>
      </form>
    </main>
  );
}
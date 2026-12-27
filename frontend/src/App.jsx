import { useEffect, useRef, useState } from "react";

const SAMPLES = [
  "What is the minimum FD deposit?",
  "What is the loan foreclosure charge?",
  "Which documents are accepted for KYC?",
  "Does FinBase offer a 30-year home loan?",
];

const CSS = `
* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; color: #17202a;
  background: linear-gradient(180deg, #e8f1fb, #f7f9fc) fixed; }
main { max-width: 760px; margin: 0 auto; padding: 0 16px; min-height: 100vh;
  display: flex; flex-direction: column; }
header { display: flex; justify-content: space-between; align-items: center;
  padding: 0 18px; margin: 16px 0; border-radius: 14px; color: white;
  background: linear-gradient(135deg, #0b3d78, #0b7285); }
header h2 { font-size: 20px; }
.msg { padding: 12px 16px; border-radius: 16px; margin: 8px 0; line-height: 1.55;
  white-space: pre-wrap; }
.user { background: #0b5cab; color: white; margin-left: auto; width: fit-content;
  max-width: 80%; border-bottom-right-radius: 4px; }
.bot { background: white; margin-right: 8%; border-bottom-left-radius: 4px;
  box-shadow: 0 2px 8px rgba(15, 40, 70, 0.08); }
.warn { background: #fff7e0; border: 1px solid #f2d98a; }
.src { font-size: 12px; color: #3d5a73; background: #eef4fa; border-radius: 8px;
  padding: 6px 10px; margin-top: 8px; white-space: normal; }
.samples { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 10px; margin-top: 24px; }
.samples button { text-align: left; padding: 16px; }
form { display: flex; gap: 8px; position: sticky; bottom: 0; margin-top: auto;
  padding: 12px 0; background: #f7f9fc; }
input { flex: 1; min-width: 0; padding: 13px 18px; font-size: 15px;
  border: 1px solid #c5d3e0; border-radius: 24px; outline-color: #0b5cab; }
button { padding: 9px 16px; border: 1px solid #c5d3e0; border-radius: 12px;
  background: white; color: #0b5cab; cursor: pointer; }
button:hover:not(:disabled) { border-color: #0b5cab; }
button:disabled { opacity: 0.5; }
form button { background: #0b5cab; color: white; border-radius: 24px; padding: 0 22px; }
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
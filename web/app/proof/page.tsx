import Benchmark from "../benchmark"
export default function Proof(){return <article>
<small>03 / Evidence</small><h1>Which version was right?</h1>
<p>Built on HydraDB and SelfGraph. All 150 FinanceBench questions' graph reads replay identically on HydraDB and SQLite; the numbers below were computed on SQLite.</p>
<p>On FinanceBench’s 150 public questions, Restated answered 73 correctly under strict instructions. Vector retrieval answered 48. The paired gain was 16.7 percentage points, with a 95% bootstrap interval of 10.0 to 23.3 points.</p>
<h2>FinanceBench</h2>
<p>Both systems used GPT-4o-mini and the same eight retrieved passages. Restated also received SelfGraph facts. Twenty questions were used during development.</p>
<div className="scroll"><table><thead><tr><th>System</th><th>Correct</th><th>Incorrect</th><th>Refused</th></tr></thead><tbody>
{[["Vector RAG · strict",48,23,79],["Restated · strict",73,36,41],["Vector RAG · best effort",60,55,35],["Restated · best effort",81,61,8],["Restated · gated",54,48,48]].map(([name,a,b,c])=><tr key={name}><td>{name}</td><td>{a}</td><td>{b}</td><td>{c}</td></tr>)}</tbody></table></div>
<p>Strict precision among answered questions was 67% for Restated and 68% for RAG. The abstention gate did not significantly reduce errors. On the untouched 130 questions, strict correct counts were 60 and 38 respectively.</p>
<h2>Sixteen confirmed revisions</h2>
<table><thead><tr><th>Question</th><th>RAG</th><th>Restated</th></tr></thead><tbody><tr><td>Originally reported</td><td>4/16</td><td>13/16</td></tr><tr><td>Currently reported</td><td>4/16</td><td>10/16</td></tr></tbody></table>
<p>This small hand-confirmed slice uses best-effort answers. Its results do not estimate revision frequency. The benchmark uses extracted PDF facts, while the live viewer uses SEC XBRL.</p>
<h2>Filing explanations</h2><p>In a convenience sample of ten Apple and ten Amazon events with evidence, all 20 quotes supported the assigned category. Eighteen were reclassifications and two concerned accounting changes. This checks quote support only. It does not measure cause accuracy for individual figures or test the error-correction category.</p>
<Benchmark/><br/>
<a href="https://github.com/isthatananya/restated/blob/main/results/report.md">Read the full evaluation ↗</a></article>}

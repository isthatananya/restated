import results from "./scores.json"

export default function Benchmark(){
 return <><h2>RestateBench</h2>
 <p>{results.questions} questions across {results.companies} companies. Each company contributes an original and current question for a changed figure and a matched unchanged control.</p>
 <div className="scroll"><table><thead><tr><th>Outcome</th><th>Vector RAG</th><th>Restated</th></tr></thead><tbody>
 {(["correct","incorrect","refused","other_version"] as const).map(metric=><tr key={metric}><td>{metric.replace("_"," ")}</td>
 {(["rag","restated"] as const).map(arm=>{
 const row=results[arm][metric]
 return <td key={arm}>{row.count} / {row.total}<sub>{row.ci.join(" to ")}% CI</sub></td>})}</tr>)}</tbody></table></div>
 <p>Paired accuracy gain {results.gain_pp} points (95% CI {results.gain_ci.join(" to ")}). Intervals resample whole companies. Other-version answers count as incorrect and are measured only on changed figures.</p>
 <p>Both arms use the same model and TF-IDF passages from two SEC filings. The graph receives the exact concept and period. Its data comes from the same XBRL feed as the answer key. This tests version lookup under favorable conditions and does not measure free-form question parsing.</p>
 <a href="https://github.com/isthatananya/restated/tree/main/bench">Questions, outputs and scoring method ↗</a></>
}

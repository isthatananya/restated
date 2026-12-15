export default function Method(){return <article><small>04 / Method</small><h1>One period, two clocks.</h1>
<p>Built on HydraDB SelfGraph.</p>
<p>Take Adobe’s debt and capital lease obligations on December 2, 2016. The 2016 annual filing showed 1,902,068 in the source table’s units. The 2017 report showed 1,892,200 for the same date.</p>
<h2>What the graph changed</h2><pre className="scroll">graph.diff · Adobe · 2016-12-02{"\n"}− 1,902,068    2016 10-K   p.61{"\n"}+ 1,892,200    2017 10-K   p.57</pre>
<p><a href="https://github.com/isthatananya/restated/blob/main/results/restatement_diff_example.txt">Inspect the recorded graph.diff ↗</a></p>
<h2>How a date becomes a query</h2><p><code>as_of</code> selects the fiscal period end. <code>known_at</code> selects the graph write clock captured after loading each filing date in order. HydraDB SelfGraph retires superseded relationships and keeps the previous versions. The browser reads the last exported version available at the chosen filing.</p>
<h2>What counts as a revision?</h2><p>We match company, taxonomy, concept, unit and exact period boundaries. Each later filing that changes a value creates a revision event. The default view covers 41 headline tags and requires a move above both 0.5% and $1 million. Show all revisions includes smaller moves, notes and other units.</p>
<p>Tagging changes, stock splits, new classifications and discontinued operations can change a figure. A revision alone does not establish an accounting error. Filing dates have day-level precision. Accession order breaks same-day ties.</p></article>}

"""Report Generator Service.

Renders self-contained, standalone printable HTML/PDF evaluation reports
from resume analysis results.
"""

import html

from resume_analyzer.models.analysis import AnalysisResult


class ReportGeneratorService:
    """Service for generating standalone printable HTML/PDF reports."""

    def generate_html_report(self, result: AnalysisResult) -> str:
        """Generate a complete standalone HTML document for printing or PDF export.

        Args:
            result: The resume AnalysisResult data model.

        Returns:
            Rendered HTML string ready for display, printing, or PDF generation.
        """
        candidate_name = html.escape(
            result.filename.replace(".pdf", "").replace("_", " ")
        )
        summary_text = html.escape(result.summary)
        timestamp = html.escape(result.timestamp)

        # Build subscores rows
        subscores_html = f"""
        <tr>
            <td><strong>Impact & Metrics</strong></td>
            <td>{result.scores.impact}/100</td>
            <td><div class="meter"><div class="fill" style="width: {result.scores.impact}%;"></div></div></td>
        </tr>
        <tr>
            <td><strong>Brevity & Conciseness</strong></td>
            <td>{result.scores.brevity}/100</td>
            <td><div class="meter"><div class="fill" style="width: {result.scores.brevity}%;"></div></div></td>
        </tr>
        <tr>
            <td><strong>Style & Professionalism</strong></td>
            <td>{result.scores.style}/100</td>
            <td><div class="meter"><div class="fill" style="width: {result.scores.style}%;"></div></div></td>
        </tr>
        <tr>
            <td><strong>Structure & Layout</strong></td>
            <td>{result.scores.structure}/100</td>
            <td><div class="meter"><div class="fill" style="width: {result.scores.structure}%;"></div></div></td>
        </tr>
        <tr>
            <td><strong>Skills Match</strong></td>
            <td>{result.scores.skills_match}/100</td>
            <td><div class="meter"><div class="fill" style="width: {result.scores.skills_match}%;"></div></div></td>
        </tr>
        """

        # Build ATS checks rows
        ats_rows = []
        for check in result.ats_checks:
            status_badge = (
                '<span class="badge pass">PASS</span>'
                if check.passed
                else '<span class="badge fail">ISSUE</span>'
            )
            issue_text = (
                f"<br><small style='color: #c00;'>{html.escape(check.issue or '')}</small>"
                if check.issue
                else ""
            )
            suggestion_text = (
                f"<br><small style='color: #555;'>💡 {html.escape(check.suggestion or '')}</small>"
                if check.suggestion
                else ""
            )
            ats_rows.append(
                f"<tr><td>{status_badge}</td><td><strong>{html.escape(check.rule_name)}</strong> ({html.escape(check.category)}){issue_text}{suggestion_text}</td></tr>"
            )
        ats_html = "\n".join(ats_rows)

        # Build suggestions
        suggestions_html = ""
        if result.suggestions:
            s_list = []
            for s in result.suggestions:
                s_list.append(
                    f"""
                    <div class="card suggestion">
                        <div class="suggestion-header">
                            <strong>{html.escape(s.title)}</strong>
                            <span class="badge priority">Priority {s.priority} • {html.escape(s.category.value)}</span>
                        </div>
                        <div class="diff-grid">
                            <div class="diff-box before">
                                <span class="diff-label">Original</span>
                                <div>{html.escape(s.current_text or "")}</div>
                            </div>
                            <div class="diff-box after">
                                <span class="diff-label">Recommended Revision</span>
                                <div>{html.escape(s.improved_text or "")}</div>
                            </div>
                        </div>
                        <p class="rationale"><strong>Rationale:</strong> {html.escape(s.rationale or "")}</p>
                    </div>
                    """
                )
            suggestions_html = "\n".join(s_list)

        # Build keywords
        found_tags = "".join(
            f"<span class='tag found'>✓ {html.escape(k)}</span>"
            for k in result.keyword_analysis.found_keywords
        )
        missing_tags = "".join(
            f"<span class='tag missing'>✕ {html.escape(k)}</span>"
            for k in result.keyword_analysis.missing_keywords
        )
        rec_tags = "".join(
            f"<span class='tag rec'>+ {html.escape(k)}</span>"
            for k in result.keyword_analysis.recommended_keywords
        )

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Resume Analysis Report — {candidate_name}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            color: #1e293b;
            background: #f8fafc;
            line-height: 1.5;
            margin: 0;
            padding: 30px;
        }}
        .report-container {{
            max-width: 850px;
            margin: 0 auto;
            background: #ffffff;
            padding: 40px;
            border-radius: 12px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        }}
        .report-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 2px solid #e2e8f0;
            padding-bottom: 20px;
            margin-bottom: 24px;
        }}
        .brand {{ font-size: 20px; font-weight: 800; color: #ff4d26; letter-spacing: -0.02em; }}
        .meta {{ font-size: 13px; color: #64748b; }}
        .score-hero {{
            display: flex;
            align-items: center;
            gap: 24px;
            background: #fff7f5;
            border: 1px solid #ffede8;
            padding: 24px;
            border-radius: 12px;
            margin-bottom: 24px;
        }}
        .score-num {{
            font-size: 52px;
            font-weight: 800;
            color: #ff4d26;
            line-height: 1;
        }}
        .score-summary {{ flex: 1; }}
        h2, h3 {{ color: #0f172a; margin-top: 24px; margin-bottom: 12px; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; }}
        th, td {{ padding: 10px 12px; border-bottom: 1px solid #e2e8f0; text-align: left; font-size: 14px; }}
        .meter {{ background: #f1f5f9; height: 10px; border-radius: 999px; overflow: hidden; width: 120px; }}
        .fill {{ background: linear-gradient(90deg, #ff453a 0%, #ff7a1a 50%, #e82c88 100%); height: 100%; }}
        .badge {{ padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: 700; }}
        .badge.pass {{ background: #dcfce7; color: #166534; }}
        .badge.fail {{ background: #fee2e2; color: #991b1b; }}
        .badge.priority {{ background: #fff3ed; color: #c2410c; }}
        .card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; margin-bottom: 14px; }}
        .suggestion-header {{ display: flex; justify-content: space-between; margin-bottom: 10px; }}
        .diff-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 8px; }}
        .diff-box {{ padding: 10px; border-radius: 6px; font-size: 13px; }}
        .diff-box.before {{ background: #fff1f2; border: 1px solid #fecdd3; }}
        .diff-box.after {{ background: #f0fdf4; border: 1px solid #bbf7d0; }}
        .diff-label {{ font-size: 10px; font-weight: 700; text-transform: uppercase; display: block; margin-bottom: 4px; }}
        .diff-box.before .diff-label {{ color: #be123c; }}
        .diff-box.after .diff-label {{ color: #15803d; }}
        .rationale {{ font-size: 12px; color: #475569; margin: 0; }}
        .tag {{ display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; margin: 3px; }}
        .tag.found {{ background: #dcfce7; color: #166534; }}
        .tag.missing {{ background: #fee2e2; color: #991b1b; }}
        .tag.rec {{ background: #fff3ed; color: #c2410c; border: 1px solid #fed7aa; }}
        @media print {{
            body {{ background: #ffffff; padding: 0; }}
            .report-container {{ box-shadow: none; padding: 0; }}
            .no-print {{ display: none; }}
        }}
    </style>
</head>
<body>
    <div class="report-container">
        <div class="report-header">
            <div>
                <div class="brand">ResumeAI Analysis Report</div>
                <div class="meta">{result.filename} • Analyzed on {timestamp}</div>
            </div>
            <div class="no-print">
                <button onclick="window.print()" style="background: linear-gradient(135deg, #ff453a 0%, #e82c88 100%); color: #fff; border: none; padding: 9px 18px; border-radius: 8px; cursor: pointer; font-weight: 700; box-shadow: 0 4px 14px rgba(255, 77, 38, 0.35);">🖨️ Print / Save as PDF</button>
            </div>
        </div>

        <div class="score-hero">
            <div class="score-num">{result.scores.overall}</div>
            <div class="score-summary">
                <h3 style="margin: 0 0 6px 0;">Overall Resume Score (0-100)</h3>
                <p style="margin: 0; font-size: 14px; color: #475569;">{summary_text}</p>
            </div>
        </div>

        <h3>Detailed Category Breakdown</h3>
        <table>
            <thead><tr><th>Category</th><th>Score</th><th>Rating</th></tr></thead>
            <tbody>{subscores_html}</tbody>
        </table>

        <h3>ATS Compatibility Checks</h3>
        <table>
            <thead><tr><th style="width: 80px;">Status</th><th>Rule & Findings</th></tr></thead>
            <tbody>{ats_html}</tbody>
        </table>

        <h3>High-Impact Rewrite Suggestions</h3>
        {suggestions_html}

        <h3>Keyword & Skills Analysis</h3>
        <p><strong>Found:</strong> {found_tags or "None"}</p>
        <p><strong>Missing:</strong> {missing_tags or "None"}</p>
        <p><strong>Recommended:</strong> {rec_tags or "None"}</p>
    </div>
</body>
</html>"""

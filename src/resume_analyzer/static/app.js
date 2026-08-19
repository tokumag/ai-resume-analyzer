/**
 * AI Resume Analyzer — Frontend Application Logic
 * Integrates with FastAPI backend for parsing, analysis, and reporting.
 */

document.addEventListener('DOMContentLoaded', () => {
  // DOM Elements
  const dropzone = document.getElementById('dropzone');
  const fileInput = document.getElementById('file-input');
  const filePreview = document.getElementById('file-preview');
  const previewFilename = document.getElementById('preview-filename');
  const previewFilesize = document.getElementById('preview-filesize');
  const btnRemoveFile = document.getElementById('btn-remove-file');
  const btnAnalyze = document.getElementById('btn-analyze');
  const btnLoadDemo = document.getElementById('btn-load-demo');
  const analysisForm = document.getElementById('analysis-form');
  const accordionToggle = document.getElementById('accordion-toggle');
  const optionsAccordion = document.getElementById('options-accordion');
  const accordionIcon = document.getElementById('accordion-icon');

  const uploadSection = document.getElementById('upload-section');
  const loadingState = document.getElementById('loading-state');
  const resultsSection = document.getElementById('results-section');
  const btnNewAnalysis = document.getElementById('btn-new-analysis');
  const btnExportJson = document.getElementById('btn-export-json');

  let selectedFile = null;
  let currentAnalysisData = null;

  // =========================================================================
  // Accordion Toggle
  // =========================================================================
  accordionToggle.addEventListener('click', () => {
    const isCollapsed = optionsAccordion.classList.toggle('collapsed');
    accordionIcon.textContent = isCollapsed ? '▼' : '▲';
  });

  // =========================================================================
  // Drag and Drop & File Selection
  // =========================================================================
  dropzone.addEventListener('click', () => fileInput.click());

  ['dragenter', 'dragover'].forEach(eventName => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      dropzone.classList.add('dragover');
    });
  });

  ['dragleave', 'drop'].forEach(eventName => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
    });
  });

  dropzone.addEventListener('drop', (e) => {
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileSelected(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener('change', (e) => {
    if (e.target.files && e.target.files.length > 0) {
      handleFileSelected(e.target.files[0]);
    }
  });

  btnRemoveFile.addEventListener('click', (e) => {
    e.stopPropagation();
    resetFileInput();
  });

  function handleFileSelected(file) {
    const validExtensions = ['.pdf', '.png', '.jpg', '.jpeg', '.webp'];
    const fileName = file.name.toLowerCase();
    const isValid = validExtensions.some(ext => fileName.endsWith(ext));
    if (!isValid) {
      alert('Please select a valid PDF or image file (.pdf, .png, .jpg, .jpeg, .webp).');
      return;
    }
    selectedFile = file;
    previewFilename.textContent = file.name;
    previewFilesize.textContent = formatBytes(file.size);
    dropzone.style.display = 'none';
    filePreview.style.display = 'flex';
    btnAnalyze.disabled = false;
  }

  function resetFileInput() {
    selectedFile = null;
    fileInput.value = '';
    dropzone.style.display = 'block';
    filePreview.style.display = 'none';
    btnAnalyze.disabled = true;
  }

  function formatBytes(bytes, decimals = 2) {
    if (!bytes) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
  }

  // =========================================================================
  // Demo Resume Generation & Instant Load
  // =========================================================================
  btnLoadDemo.addEventListener('click', async () => {
    // Generate mock PDF byte array
    const samplePdfBytes = buildMockPdfBytes();
    const demoBlob = new Blob([samplePdfBytes], { type: 'application/pdf' });
    const demoFile = new File([demoBlob], 'alex_mercer_resume.pdf', { type: 'application/pdf' });

    document.getElementById('target-role').value = 'Senior Backend Engineer';
    document.getElementById('job-description').value = 'FastAPI, PostgreSQL, Docker, AWS and microservices architecture experience required.';
    optionsAccordion.classList.remove('collapsed');
    accordionIcon.textContent = '▲';

    handleFileSelected(demoFile);
  });

  function buildMockPdfBytes() {
    const text = "Alex Mercer\nalex.mercer@example.com | (555) 234-5678\nExperience: Senior Backend Engineer at CloudScale Inc.";
    const streamBytes = `BT\n/F1 10 Tf\n12 TL\n50 750 Td\n(${text.replace(/\n/g, ") Tj T* (")}) Tj\nET`;
    const pdf = `%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n4 0 obj\n<< /Length ${streamBytes.length} >>\nstream\n${streamBytes}\nendstream\nendobj\n5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\nxref\n0 6\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000244 00000 n \n0000000350 00000 n \ntrailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n430\n%%EOF`;
    return new TextEncoder().encode(pdf);
  }

  // =========================================================================
  // Form Submission & API Analysis Request
  // =========================================================================
  analysisForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!selectedFile) return;

    const targetRole = document.getElementById('target-role').value.trim();
    const jobDescription = document.getElementById('job-description').value.trim();

    const formData = new FormData();
    formData.append('file', selectedFile);
    if (targetRole) formData.append('target_role', targetRole);
    if (jobDescription) formData.append('job_description', jobDescription);

    // Show loading state
    uploadSection.style.display = 'none';
    loadingState.style.display = 'block';
    resultsSection.style.display = 'none';

    try {
      const response = await fetch('/api/v1/analyze', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData?.error?.message || `Analysis failed with status ${response.status}`);
      }

      const data = await response.json();
      currentAnalysisData = data;
      renderAnalysisResults(data);
    } catch (err) {
      alert(`Error: ${err.message}`);
      uploadSection.style.display = 'block';
    } finally {
      loadingState.style.display = 'none';
    }
  });

  // =========================================================================
  // Render Analysis Results
  // =========================================================================
  function renderAnalysisResults(data) {
    // Header & Meta
    document.getElementById('res-candidate-name').textContent = data.filename.replace('.pdf', '');
    document.getElementById('res-meta').textContent = `${data.filename} • Analyzed on ${new Date(data.timestamp).toLocaleDateString()}`;

    // Overall Score Gauge
    const score = data.scores.overall;
    document.getElementById('overall-score-num').textContent = score;

    const circleFill = document.getElementById('score-circle-fill');
    const circumference = 2 * Math.PI * 60; // 377
    const offset = circumference - (score / 100) * circumference;
    circleFill.style.strokeDasharray = circumference;
    circleFill.style.strokeDashoffset = offset;

    // Color grading for gauge
    const badge = document.getElementById('overall-score-badge');
    if (score >= 90) {
      circleFill.style.stroke = '#00e676';
      badge.textContent = 'Excellent Match';
      badge.style.background = 'rgba(0, 230, 118, 0.15)';
      badge.style.color = '#00e676';
    } else if (score >= 80) {
      circleFill.style.stroke = '#ff4d26';
      badge.textContent = 'Strong Match';
      badge.style.background = 'rgba(255, 77, 38, 0.15)';
      badge.style.color = '#ff4d26';
    } else if (score >= 70) {
      circleFill.style.stroke = '#ffb300';
      badge.textContent = 'Moderate Match';
      badge.style.background = 'rgba(255, 179, 0, 0.15)';
      badge.style.color = '#ffb300';
    } else {
      circleFill.style.stroke = '#ff3366';
      badge.textContent = 'Needs Improvement';
      badge.style.background = 'rgba(255, 51, 102, 0.15)';
      badge.style.color = '#ff3366';
    }

    // Executive Summary
    document.getElementById('executive-summary-text').textContent = data.summary;

    // Subscores
    const setSubscore = (id, barId, val) => {
      document.getElementById(id).textContent = `${val}/100`;
      document.getElementById(barId).style.width = `${val}%`;
    };
    setSubscore('score-impact', 'bar-impact', data.scores.impact);
    setSubscore('score-brevity', 'bar-brevity', data.scores.brevity);
    setSubscore('score-style', 'bar-style', data.scores.style);
    setSubscore('score-structure', 'bar-structure', data.scores.structure);
    setSubscore('score-skills', 'bar-skills', data.scores.skills_match);

    // Target Role Fit
    const targetFitCard = document.getElementById('target-fit-card');
    if (data.target_role_fit) {
      targetFitCard.style.display = 'block';
      document.getElementById('fit-role-title').textContent = data.target_role_fit.target_role;
      document.getElementById('fit-score-val').textContent = `${data.target_role_fit.alignment_score}%`;

      const strengthsList = document.getElementById('fit-strengths');
      strengthsList.innerHTML = data.target_role_fit.key_strengths.map(s => `<li>${escapeHtml(s)}</li>`).join('');

      const gapsList = document.getElementById('fit-gaps');
      gapsList.innerHTML = data.target_role_fit.critical_gaps.map(g => `<li>${escapeHtml(g)}</li>`).join('');
    } else {
      targetFitCard.style.display = 'none';
    }

    // ATS Checks
    renderATSChecks(data.ats_checks);

    // Actionable Suggestions
    renderSuggestions(data.suggestions);

    // Keyword Analysis
    renderKeywords(data.keyword_analysis);

    // Section Feedback
    renderSectionFeedbacks(data.section_feedbacks);

    // Show Results
    resultsSection.style.display = 'block';
  }

  // =========================================================================
  // Render ATS Checks & Filters
  // =========================================================================
  function renderATSChecks(checks) {
    const list = document.getElementById('ats-checklist');
    const passedCount = checks.filter(c => c.passed).length;
    const failedCount = checks.filter(c => !c.passed).length;

    document.getElementById('count-all').textContent = checks.length;
    document.getElementById('count-passed').textContent = passedCount;
    document.getElementById('count-failed').textContent = failedCount;

    const renderList = (filter) => {
      list.innerHTML = '';
      const filtered = checks.filter(c => {
        if (filter === 'passed') return c.passed;
        if (filter === 'failed') return !c.passed;
        return true;
      });

      filtered.forEach(c => {
        const item = document.createElement('div');
        item.className = `ats-item ${c.passed ? 'passed' : 'failed'}`;
        item.innerHTML = `
          <div class="ats-status-icon">${c.passed ? '✓' : '✕'}</div>
          <div class="ats-body">
            <div class="ats-header-row">
              <span class="ats-rule-name">${escapeHtml(c.rule_name)}</span>
              <span class="ats-category-badge">${escapeHtml(c.category)}</span>
            </div>
            ${(c.issue || c.issue_description) ? `<div class="ats-issue">${escapeHtml(c.issue || c.issue_description)}</div>` : ''}
            ${c.suggestion ? `<div class="ats-suggestion">💡 ${escapeHtml(c.suggestion)}</div>` : ''}
          </div>
        `;
        list.appendChild(item);
      });
    };

    renderList('all');

    // Filter Buttons
    document.querySelectorAll('.filter-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        renderList(btn.dataset.filter);
      });
    });
  }

  // =========================================================================
  // Render Suggestions
  // =========================================================================
  function renderSuggestions(suggestions) {
    const container = document.getElementById('suggestions-container');
    container.innerHTML = '';

    if (!suggestions || suggestions.length === 0) {
      container.innerHTML = '<div style="color: var(--text-muted);">No critical suggestions found. Excellent job!</div>';
      return;
    }

    suggestions.forEach(s => {
      const card = document.createElement('div');
      card.className = 'suggestion-card';
      card.innerHTML = `
        <div class="suggestion-header">
          <div class="suggestion-title">
            <span>${escapeHtml(s.title)}</span>
          </div>
          <span class="priority-badge priority-${s.priority}">Priority ${s.priority} • ${escapeHtml(s.category)}</span>
        </div>
        <div class="diff-container">
          <div class="diff-box before">
            <span class="diff-label">Original</span>
            ${escapeHtml(s.current_text)}
          </div>
          <div class="diff-box after">
            <span class="diff-label">Recommended Revision</span>
            ${escapeHtml(s.improved_text)}
          </div>
        </div>
        <div class="suggestion-rationale">
          <strong>Why this works:</strong> ${escapeHtml(s.rationale)}
        </div>
      `;
      container.appendChild(card);
    });
  }

  // =========================================================================
  // Render Keywords
  // =========================================================================
  function renderKeywords(kw) {
    const foundBox = document.getElementById('tags-found');
    const missingBox = document.getElementById('tags-missing');
    const recBox = document.getElementById('tags-recommended');

    foundBox.innerHTML = (kw.found_keywords || []).map(k => `<span class="tag tag-found">✓ ${escapeHtml(k)}</span>`).join('') || '<span class="text-muted">None</span>';
    missingBox.innerHTML = (kw.missing_keywords || []).map(k => `<span class="tag tag-missing">✕ ${escapeHtml(k)}</span>`).join('') || '<span class="text-muted">None</span>';
    recBox.innerHTML = (kw.recommended_keywords || []).map(k => `<span class="tag tag-recommended">+ ${escapeHtml(k)}</span>`).join('') || '<span class="text-muted">None</span>';
  }

  // =========================================================================
  // Render Section Feedbacks
  // =========================================================================
  function renderSectionFeedbacks(feedbacks) {
    const container = document.getElementById('sections-feedback-container');
    container.innerHTML = '';

    (feedbacks || []).forEach(f => {
      const item = document.createElement('div');
      item.className = 'sec-accordion-item';
      item.innerHTML = `
        <div class="sec-header">
          <span class="sec-title">${escapeHtml(f.section_name)}</span>
          <span class="sec-score">${f.score}/100</span>
        </div>
        <div class="sec-body">
          ${f.strengths?.length ? `
            <div class="sec-feedback-block">
              <h5 style="color: var(--success);">Strengths</h5>
              <ul>${f.strengths.map(s => `<li>${escapeHtml(s)}</li>`).join('')}</ul>
            </div>
          ` : ''}
          ${f.weaknesses?.length ? `
            <div class="sec-feedback-block">
              <h5 style="color: var(--danger);">Areas for Improvement</h5>
              <ul>${f.weaknesses.map(w => `<li>${escapeHtml(w)}</li>`).join('')}</ul>
            </div>
          ` : ''}
          ${f.recommendations?.length ? `
            <div class="sec-feedback-block">
              <h5 style="color: var(--info);">Action Recommendations</h5>
              <ul>${f.recommendations.map(r => `<li>${escapeHtml(r)}</li>`).join('')}</ul>
            </div>
          ` : ''}
        </div>
      `;
      container.appendChild(item);
    });
  }

  // =========================================================================
  // Export & Navigation Actions
  // =========================================================================
  const btnPrintReport = document.getElementById('btn-print-report');
  if (btnPrintReport) {
    btnPrintReport.addEventListener('click', async () => {
      if (!currentAnalysisData) return;
      try {
        const res = await fetch('/api/v1/export/report', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(currentAnalysisData),
        });
        if (!res.ok) throw new Error('Failed to generate report');
        const htmlText = await res.text();
        const printWindow = window.open('', '_blank');
        if (printWindow) {
          printWindow.document.write(htmlText);
          printWindow.document.close();
        }
      } catch (err) {
        alert(`Could not generate report: ${err.message}`);
      }
    });
  }

  btnExportJson.addEventListener('click', () => {
    if (!currentAnalysisData) return;
    const blob = new Blob([JSON.stringify(currentAnalysisData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `resume_analysis_${currentAnalysisData.filename.replace('.pdf', '')}.json`;
    a.click();
    URL.revokeObjectURL(url);
  });

  btnNewAnalysis.addEventListener('click', () => {
    resultsSection.style.display = 'none';
    uploadSection.style.display = 'block';
    resetFileInput();
  });

  function escapeHtml(str) {
    if (!str) return '';
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }
});

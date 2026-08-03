/**
 * IntelliMac.ai Platform — Frontend Application Engine
 * Manages REST API interaction, SSE real-time log streaming, stakeholder SRS edits, and multi-agent artifact display.
 */

let currentProjectId = null;
let currentProjectData = null;
let currentSrsTab = 'summary';
let currentCodeTab = 'main.py';
let sseEventSource = null;

// Preset Application Scenarios
const PRESETS = {
    food: {
        company: "Delivero Enterprise Inc",
        idea: "I want an online food delivery application where users can order food, restaurants can manage menus, and delivery partners can track orders."
    },
    banking: {
        company: "NextGen Global Bank",
        idea: "Build an online banking application supporting customer accounts, transfer limits, teller portals, and dual-approval admin workflows."
    },
    trading: {
        company: "QuantTrade Capital",
        idea: "Develop an algorithmic trading platform with multi-agent market analysts, sentiment scrapers, risk managers, and real-time execution engine."
    }
};

document.addEventListener('DOMContentLoaded', () => {
    fetchRagGuidelines();
    fetchProjectHistory();
    fetchSystemStatus();
    showEmptyState();
});

async function fetchSystemStatus() {
    try {
        const res = await fetch('/api/status');
        if (!res.ok) return;
        const status = await res.json();
        const badge = document.getElementById('llm-provider-badge');
        const text = document.getElementById('llm-provider-text');

        const provider = status.llm_provider || 'local-engine';
        const names = { groq: 'GROQ', openai: 'OpenAI', gemini: 'Gemini' };
        const label = names[provider] || (provider === 'local-engine' ? 'Local Engine' : provider.toUpperCase());
        const model = status.llm_model ? ` · ${status.llm_model}` : '';

        badge.classList.remove('hidden');
        text.textContent = `${label}${model}`;
        badge.className = "badge-status " + (provider === 'local-engine' ? "status-idle" : "status-active");
        badge.title = `LLM engine powering all agents`;
    } catch (e) {
        console.error("Error fetching system status:", e);
    }
}

async function fetchProjectHistory() {
    try {
        const res = await fetch('/api/projects');
        if (!res.ok) return [];
        const projects = await res.json();
        renderProjectHistory(projects);
        return projects;
    } catch (e) {
        console.error("Error fetching project history:", e);
        return [];
    }
}

function renderProjectHistory(projects) {
    const dropdown = document.getElementById('project-history-dropdown');
    if (!dropdown) return;

    if (!projects || projects.length === 0) {
        dropdown.innerHTML = `<div class="text-xs text-slate-400 p-3 italic">No projects yet. Start a new one!</div>`;
        return;
    }

    dropdown.innerHTML = projects.slice(0, 15).map(p => `
        <button onclick="loadProject('${p.project_id}')" class="w-full text-left p-2.5 rounded-lg hover:bg-slate-800/60 transition-all space-y-1">
            <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-bold text-slate-200 truncate">${escapeHtml(p.company_name)}</span>
                <span class="text-[9px] font-mono px-1.5 py-0.5 rounded ${statusPillClass(p.status)}">${escapeHtml(p.status)}</span>
            </div>
            <div class="text-[10px] text-slate-400 truncate">${escapeHtml(p.idea)}</div>
        </button>
    `).join('');
}

function statusPillClass(status) {
    if (status === 'COMPLETED' || status === 'APPROVED') return 'bg-emerald-500/20 text-emerald-400';
    if (status === 'STAKEHOLDER_REVIEW') return 'bg-amber-500/20 text-amber-400';
    return 'bg-indigo-500/20 text-indigo-400';
}

function toggleProjectHistory() {
    const dropdown = document.getElementById('project-history-dropdown');
    if (dropdown) dropdown.classList.toggle('hidden');
}

async function loadProject(projectId) {
    document.getElementById('project-history-dropdown')?.classList.add('hidden');
    try {
        const res = await fetch(`/api/projects/${projectId}`);
        if (!res.ok) {
            alert(`Could not load project: ${res.status}`);
            return;
        }
        currentProjectData = await res.json();
        currentProjectId = currentProjectData.project_id;

        if (sseEventSource) sseEventSource.close();
        setupSseStream(currentProjectId);
        renderProjectState(currentProjectData);

        if (currentProjectData.status === "AWAITING_CLARIFICATION" && currentProjectData.clarifications.length > 0) {
            showClarificationsModal(currentProjectData.clarifications);
        }
    } catch (e) {
        console.error("Error loading project:", e);
    }
}

function loadPreset(key) {
    const p = PRESETS[key];
    if (p) {
        document.getElementById('modal-company-name').value = p.company;
        document.getElementById('modal-idea-text').value = p.idea;
        openNewProjectModal();
    }
}

function showEmptyState() {
    document.getElementById('workspace-empty-state').classList.remove('hidden');
    document.getElementById('workspace-main').classList.add('hidden');
    document.getElementById('approval-banner').classList.add('hidden');
    document.getElementById('tasks-card').classList.add('hidden');
    document.getElementById('code-card').classList.add('hidden');

    if (sseEventSource) {
        sseEventSource.close();
        sseEventSource = null;
    }
    currentProjectId = null;
    currentProjectData = null;
    document.getElementById('terminal-logs').innerHTML = '<div class="text-slate-500 italic">[System Initialized] Awaiting application prompt...</div>';
    updateStatus("READY", "Ready");
}

function renderWorkspaceVisibility(data) {
    const empty = document.getElementById('workspace-empty-state');
    const main = document.getElementById('workspace-main');
    const tasksCard = document.getElementById('tasks-card');
    const codeCard = document.getElementById('code-card');

    if (!data || !data.project_id) {
        showEmptyState();
        return;
    }
    empty.classList.add('hidden');
    main.classList.remove('hidden');

    if (data.tasks && data.tasks.length > 0) {
        tasksCard.classList.remove('hidden');
    } else {
        tasksCard.classList.add('hidden');
    }

    if (data.artifacts) {
        codeCard.classList.remove('hidden');
    } else {
        codeCard.classList.add('hidden');
    }
}

function openNewProjectModal() {
    document.getElementById('new-project-modal').classList.remove('hidden');
}

function closeNewProjectModal() {
    document.getElementById('new-project-modal').classList.add('hidden');
}

async function submitNewProject() {
    const company = document.getElementById('modal-company-name').value;
    const idea = document.getElementById('modal-idea-text').value;

    if (!idea || idea.trim().length === 0) {
        alert("Please enter a natural language application idea.");
        return;
    }

    closeNewProjectModal();
    updateStatus("ANALYZING", "Requirement Analyst Agent Running...");

    try {
        const response = await fetch('/api/projects', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ idea: idea, company_name: company })
        });
        if (!response.ok) {
            const detail = await response.json().catch(() => ({}));
            alert(`Server error (${response.status}): ${detail.detail || response.statusText}`);
            return;
        }
        currentProjectData = await response.json();
        currentProjectId = currentProjectData.project_id;

        setupSseStream(currentProjectId);
        renderProjectState(currentProjectData);

        // Check if clarification questions were generated
        if (currentProjectData.status === "AWAITING_CLARIFICATION" && currentProjectData.clarifications.length > 0) {
            showClarificationsModal(currentProjectData.clarifications);
        }

        fetchProjectHistory();

    } catch (err) {
        console.error("Error creating project:", err);
        alert("Failed to start project pipeline. Check server connection.");
    }
}

function setupSseStream(projectId) {
    if (sseEventSource) {
        sseEventSource.close();
    }
    const terminal = document.getElementById('terminal-logs');
    terminal.innerHTML = ''; // clear log feed

    sseEventSource = new EventSource(`/api/projects/${projectId}/stream`);

    sseEventSource.onmessage = (event) => {
        const payload = JSON.parse(event.data);
        appendTerminalLog(payload.message);
        
        if (payload.node && payload.node !== 'history') {
            highlightNode(payload.node);
        }

        refreshProjectState();
    };

    sseEventSource.onerror = (err) => {
        console.warn("SSE stream closed or re-connecting.");
    };
}

async function refreshProjectState() {
    if (!currentProjectId) return;
    try {
        const res = await fetch(`/api/projects/${currentProjectId}`);
        if (res.ok) {
            currentProjectData = await res.json();
            renderProjectState(currentProjectData);
        }
    } catch (e) {
        console.error("Error refreshing state:", e);
    }
}

function renderProjectState(data) {
    if (!data) return;

    renderWorkspaceVisibility(data);
    updateStatus(data.status, data.current_step || data.status);
    updateNodeHighlights(data);

    // SRS Rendering
    if (data.srs) {
        document.getElementById('srs-project-title').textContent = data.srs.project_title;
        document.getElementById('srs-version-tag').textContent = `v${data.srs.version}`;
        document.getElementById('srs-summary-text').textContent = data.srs.summary;
        renderSrsContent(data.srs);
    }

    // Approval Banner Gate
    const approvalBanner = document.getElementById('approval-banner');
    if (data.status === "STAKEHOLDER_REVIEW" && data.approval_status !== "APPROVED") {
        approvalBanner.classList.remove('hidden');
    } else {
        approvalBanner.classList.add('hidden');
    }

    // Tasks Board Rendering
    if (data.tasks && data.tasks.length > 0) {
        renderTaskBoard(data.tasks);
    }

    // Code & Artifacts Rendering
    if (data.artifacts) {
        renderArtifacts(data.artifacts);
    }
}

function updateStatus(status, text) {
    const badge = document.getElementById('project-status-badge');
    const statusText = document.getElementById('status-text');
    statusText.textContent = text || status;

    badge.className = "badge-status ";
    if (status === "READY" || status === "IDLE") {
        badge.classList.add("status-idle");
    } else if (status === "COMPLETED" || status === "APPROVED") {
        badge.classList.add("status-complete");
    } else {
        badge.classList.add("status-active");
    }
}

function updateNodeHighlights(data) {
    const nodeMap = {
        'ANALYZING': 'analyze',
        'AWAITING_CLARIFICATION': 'clarify',
        'GENERATING_SRS': 'generate_srs',
        'STAKEHOLDER_REVIEW': 'stakeholder_review',
        'REFINING_SRS': 'stakeholder_review',
        'PLANNING_TASKS': 'plan_tasks',
        'GENERATING_CODE': 'generate_code',
        'COMPLETED': 'completed'
    };

    const targetNodeId = nodeMap[data.status] || 'analyze';
    highlightNode(targetNodeId);
}

function highlightNode(nodeId) {
    document.querySelectorAll('.node-step').forEach(el => el.classList.remove('active'));
    const target = document.getElementById(`node-${nodeId}`);
    if (target) {
        target.classList.add('active');
    }
}

// Clarifications Modal
function showClarificationsModal(questions) {
    const container = document.getElementById('clarification-questions-list');
    container.innerHTML = questions.map(q => `
        <div class="bg-slate-900/90 p-4 rounded-xl border border-slate-800 space-y-2">
            <div class="flex justify-between items-center">
                <span class="text-xs font-bold text-indigo-400 uppercase font-mono">[${q.category}] ${q.id}</span>
                <span class="text-[10px] text-slate-400 font-mono">Suggested Default</span>
            </div>
            <p class="text-xs font-semibold text-slate-200">${q.question}</p>
            <input type="text" id="clarify-input-${q.id}" value="${q.suggested_answer}" class="input-text w-full mt-1">
        </div>
    `).join('');

    document.getElementById('clarification-modal').classList.remove('hidden');
}

async function submitClarifications() {
    if (!currentProjectData || !currentProjectData.clarifications) return;

    const answers = {};
    currentProjectData.clarifications.forEach(q => {
        const input = document.getElementById(`clarify-input-${q.id}`);
        if (input) {
            answers[q.id] = input.value;
        }
    });

    document.getElementById('clarification-modal').classList.add('hidden');
    updateStatus("GENERATING_SRS", "Requirement Generator Agent Compiling SRS...");

    try {
        const res = await fetch(`/api/projects/${currentProjectId}/clarify`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ answers: answers })
        });
        if (!res.ok) {
            const detail = await res.json().catch(() => ({}));
            alert(`Server error (${res.status}): ${detail.detail || res.statusText}`);
            return;
        }
        currentProjectData = await res.json();
        renderProjectState(currentProjectData);
    } catch (e) {
        console.error("Error submitting clarifications:", e);
    }
}

// SRS Tab Switcher
function switchSrsTab(tab) {
    currentSrsTab = tab;
    document.querySelectorAll('[id^="tab-btn-"]').forEach(btn => btn.classList.remove('active'));
    const activeBtn = document.getElementById(`tab-btn-${tab}`);
    if (activeBtn) activeBtn.classList.add('active');

    if (currentProjectData && currentProjectData.srs) {
        renderSrsContent(currentProjectData.srs);
    }
}

function renderSrsContent(srs) {
    const container = document.getElementById('srs-tab-content');

    if (currentSrsTab === 'summary') {
        container.innerHTML = `
            <div class="space-y-4">
                <div class="bg-slate-900/60 p-4 rounded-xl border border-slate-800">
                    <h4 class="text-xs font-semibold uppercase text-indigo-400 mb-1">Executive Summary</h4>
                    <p class="text-xs text-slate-300 leading-relaxed">${srs.summary}</p>
                </div>
                <div class="bg-slate-900/60 p-4 rounded-xl border border-slate-800">
                    <h4 class="text-xs font-semibold uppercase text-indigo-400 mb-2">Project Objectives</h4>
                    <ul class="space-y-1.5 text-xs text-slate-300">
                        ${srs.objectives.map(o => `<li class="flex items-start gap-2"><i class="fa-solid fa-circle-check text-emerald-400 mt-0.5 text-[10px]"></i> <span>${o}</span></li>`).join('')}
                    </ul>
                </div>
            </div>
        `;
    } else if (currentSrsTab === 'actors') {
        container.innerHTML = `
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                ${srs.actors.map(a => `
                    <div class="bg-slate-900/60 p-3.5 rounded-xl border border-slate-800 flex gap-3">
                        <div class="w-8 h-8 rounded-lg bg-indigo-500/20 text-indigo-400 flex items-center justify-center font-bold text-xs">
                            <i class="fa-solid fa-user-tag"></i>
                        </div>
                        <div>
                            <h4 class="text-xs font-bold text-slate-100">${a.name}</h4>
                            <p class="text-[11px] text-slate-400 mt-0.5">${a.role}</p>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
    } else if (currentSrsTab === 'functional') {
        container.innerHTML = `
            <div class="space-y-2.5">
                ${srs.functional_requirements.map(fr => `
                    <div class="bg-slate-900/60 p-3.5 rounded-xl border border-slate-800 flex justify-between items-start">
                        <div>
                            <div class="flex items-center gap-2">
                                <span class="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-indigo-500/20 text-indigo-400 border border-indigo-500/30">${fr.id}</span>
                                <h4 class="text-xs font-bold text-slate-200">${fr.title}</h4>
                            </div>
                            <p class="text-xs text-slate-300 mt-1">${fr.description}</p>
                        </div>
                        <span class="px-2 py-0.5 text-[9px] font-mono rounded bg-slate-800 text-slate-400">${fr.priority}</span>
                    </div>
                `).join('')}
            </div>
        `;
    } else if (currentSrsTab === 'nonfunctional') {
        container.innerHTML = `
            <div class="space-y-2.5">
                ${srs.non_functional_requirements.map(nfr => `
                    <div class="bg-slate-900/60 p-3.5 rounded-xl border border-slate-800">
                        <div class="flex items-center gap-2 mb-1">
                            <span class="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">${nfr.id}</span>
                            <h4 class="text-xs font-bold text-slate-200">${nfr.title}</h4>
                        </div>
                        <p class="text-xs text-slate-300">${nfr.description}</p>
                    </div>
                `).join('')}
            </div>
        `;
    } else if (currentSrsTab === 'constraints') {
        container.innerHTML = `
            <div class="space-y-4">
                <div class="bg-slate-900/60 p-4 rounded-xl border border-slate-800">
                    <h4 class="text-xs font-semibold uppercase text-amber-400 mb-2">Technical Constraints</h4>
                    <ul class="space-y-1.5 text-xs text-slate-300">
                        ${srs.constraints.map(c => `<li class="flex items-start gap-2"><i class="fa-solid fa-triangle-exclamation text-amber-400 mt-0.5 text-[10px]"></i> <span>${c}</span></li>`).join('')}
                    </ul>
                </div>
                <div class="bg-slate-900/60 p-4 rounded-xl border border-slate-800">
                    <h4 class="text-xs font-semibold uppercase text-indigo-400 mb-2">System Assumptions</h4>
                    <ul class="space-y-1.5 text-xs text-slate-300">
                        ${srs.assumptions.map(a => `<li class="flex items-start gap-2"><i class="fa-solid fa-lightbulb text-indigo-400 mt-0.5 text-[10px]"></i> <span>${a}</span></li>`).join('')}
                    </ul>
                </div>
            </div>
        `;
    }
}

// Stakeholder Refinement Trigger
async function submitStakeholderRefinement() {
    const input = document.getElementById('refinement-input');
    const text = input.value;

    if (!text || text.trim().length === 0) {
        alert("Please enter a custom stakeholder requirement modification.");
        return;
    }

    updateStatus("REFINING_SRS", "Refinement Agent updating SRS dependencies...");

    try {
        const res = await fetch(`/api/projects/${currentProjectId}/refine`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                edits: [{
                    section: "functional_requirements",
                    new_val: text,
                    refinement_reason: "Stakeholder manual requirement modification"
                }]
            })
        });

        if (!res.ok) {
            const detail = await res.json().catch(() => ({}));
            alert(`Server error (${res.status}): ${detail.detail || res.statusText}`);
            return;
        }
        currentProjectData = await res.json();
        renderProjectState(currentProjectData);
        input.value = '';
    } catch (e) {
        console.error("Error refining SRS:", e);
    }
}

// Approve SRS Gate
async function approveProject() {
    if (!currentProjectId) return;
    updateStatus("PLANNING_TASKS", "Development Planning Agent starting...");

    try {
        const res = await fetch(`/api/projects/${currentProjectId}/approve`, {
            method: 'POST'
        });
        if (!res.ok) {
            const detail = await res.json().catch(() => ({}));
            alert(`Server error (${res.status}): ${detail.detail || res.statusText}`);
            return;
        }
        currentProjectData = await res.json();
        renderProjectState(currentProjectData);
    } catch (e) {
        console.error("Error approving project:", e);
    }
}

// Task Board Rendering
function renderTaskBoard(tasks) {
    const container = document.getElementById('tasks-container');
    const badgeCount = document.getElementById('task-count-badge');
    if (badgeCount) badgeCount.textContent = `${tasks.length} Tasks`;

    const categoryColors = {
        'Backend': 'indigo',
        'Frontend': 'cyan',
        'Database': 'emerald',
        'API': 'violet',
        'Testing': 'amber'
    };

    container.innerHTML = tasks.map(t => {
        const color = categoryColors[t.category] || 'indigo';
        return `
            <div class="bg-slate-900/60 p-3.5 rounded-xl border border-slate-800 space-y-2">
                <div class="flex justify-between items-center">
                    <span class="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-${color}-500/20 text-${color}-400 border border-${color}-500/30">
                        ${t.category} • ${t.id}
                    </span>
                    <span class="text-[10px] text-slate-400 font-mono"><i class="fa-solid fa-circle-check text-emerald-400 mr-1"></i>Ready</span>
                </div>
                <h4 class="text-xs font-bold text-slate-200">${t.title}</h4>
                <p class="text-[11px] text-slate-400 leading-snug">${t.description}</p>
            </div>
        `;
    }).join('');
}

// Render Code Artifacts
function renderArtifacts(artifacts) {
    const tabsContainer = document.getElementById('code-file-tabs');
    const codeElem = document.getElementById('code-content');
    const downloadBtn = document.getElementById('download-repo-btn');

    if (downloadBtn && currentProjectId) {
        downloadBtn.classList.remove('hidden');
        downloadBtn.classList.add('inline-flex');
    }

    const files = {};
    if (artifacts.backend_code) Object.assign(files, artifacts.backend_code);
    if (artifacts.db_schema) Object.assign(files, artifacts.db_schema);
    if (artifacts.api_specs) Object.assign(files, artifacts.api_specs);
    if (artifacts.frontend_code) Object.assign(files, artifacts.frontend_code);
    if (artifacts.testing_code) Object.assign(files, artifacts.testing_code);

    const filenames = Object.keys(files);
    if (filenames.length === 0) return;

    tabsContainer.innerHTML = filenames.map(fname => `
        <button onclick="switchCodeFile('${fname}')" class="tab-btn ${fname === currentCodeTab ? 'active' : ''}">
            ${fname}
        </button>
    `).join('');

    if (!files[currentCodeTab]) {
        currentCodeTab = filenames[0];
    }

    codeElem.textContent = files[currentCodeTab] || "// Code generation complete.";
}

function switchCodeFile(filename) {
    currentCodeTab = filename;
    if (currentProjectData && currentProjectData.artifacts) {
        renderArtifacts(currentProjectData.artifacts);
    }
}

function copyCurrentCode() {
    const code = document.getElementById('code-content').textContent;
    navigator.clipboard.writeText(code);
    alert("Code snippet copied to clipboard!");
}

function downloadRepository() {
    if (!currentProjectId) return;
    window.location.href = `/api/projects/${currentProjectId}/export`;
}

// Fetch RAG Guidelines
async function fetchRagGuidelines() {
    try {
        const res = await fetch('/api/rag/guidelines');
        if (res.ok) {
            const list = await res.json();
            const container = document.getElementById('rag-container');
            container.innerHTML = list.map(g => `
                <div class="bg-slate-900/60 p-3 rounded-lg border border-slate-800 text-xs space-y-1">
                    <div class="flex justify-between items-center">
                        <span class="font-bold text-cyan-300 text-xs">${g.title}</span>
                        <span class="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">${g.category}</span>
                    </div>
                    <ul class="text-[11px] text-slate-400 space-y-0.5">
                        ${g.applied_rules.map(r => `<li>• ${r}</li>`).join('')}
                    </ul>
                </div>
            `).join('');
        }
    } catch (e) {
        console.error("Error fetching RAG guidelines:", e);
    }
}

function appendTerminalLog(msg) {
    const terminal = document.getElementById('terminal-logs');
    const item = document.createElement('div');
    item.className = "flex gap-2 items-start py-0.5 border-b border-slate-900/50";
    
    const time = new Date().toLocaleTimeString([], { hour12: false });
    item.innerHTML = `
        <span class="text-slate-500 font-mono select-none">[${time}]</span>
        <span class="flex-1">${escapeHtml(msg)}</span>
    `;
    terminal.appendChild(item);
    terminal.scrollTop = terminal.scrollHeight;
}

function escapeHtml(str) {
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

import { renderIcons } from '../utils/icons';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { api } from '../services/apiClient';
import { SkeletonCard, SkeletonList } from '../components/Skeleton';
import { escapeHtml } from '../utils/escapeHtml';

function dateLabel(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Recently added' : date.toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
}

export function Dashboard(): HTMLElement {
  const page = document.createElement('div');
  page.className = 'dashboard-page';
  page.innerHTML = `
    <div class="page-heading">
      <span class="eyebrow"><i data-lucide="layout-dashboard" aria-hidden="true"></i> WORKSPACE OVERVIEW</span>
      <h1>Welcome to your workspace</h1>
      <p>Everything you need to turn your documents into useful answers.</p>
    </div>
    <section class="dashboard-hero" aria-label="Quick start">
      <div class="hero-copy">
        <span class="hero-kicker">INSIGHTFORGE INTELLIGENCE</span>
        <h2>Answers are closer than you think.</h2>
        <p>Bring your documents together, ask better questions, and make sense of the details in one place.</p>
        <div class="hero-actions">
          <a href="/chat" data-link class="primary-action"><i data-lucide="message-circle" aria-hidden="true"></i> Start a conversation</a>
          <a href="/documents" data-link class="secondary-action"><i data-lucide="upload" aria-hidden="true"></i> Add documents</a>
        </div>
      </div>
      <div class="hero-health">
        <span class="hero-health-top"><span class="health-dot" id="health-dot"></span> WORKSPACE HEALTH</span>
        <strong id="hero-system-status">Checking...</strong>
        <small id="hero-latency">Connecting to the API</small>
      </div>
    </section>
  `;

  const metrics = document.createElement('div');
  metrics.className = 'dashboard-metrics';
  metrics.innerHTML = Array.from({ length: 4 }, () => SkeletonCard()).join('');
  page.appendChild(metrics);

  const feeds = document.createElement('div');
  feeds.className = 'dashboard-feeds';
  feeds.innerHTML = `
    <section class="surface-card feed-card">
      <div class="feed-head"><div><h2 class="section-title">Recent documents</h2><p>Your latest knowledge sources</p></div><a href="/documents" data-link class="text-link">View all →</a></div>
      <div class="feed-list" id="recent-docs-list">${SkeletonList(3)}</div>
    </section>
    <section class="surface-card feed-card">
      <div class="feed-head"><div><h2 class="section-title">Recent conversations</h2><p>Pick up where you left off</p></div><a href="/chat" data-link class="text-link">Open chat →</a></div>
      <div class="feed-list" id="recent-chats-list">${SkeletonList(3)}</div>
    </section>
  `;
  page.appendChild(feeds);

  const shortcuts = document.createElement('div');
  shortcuts.className = 'dashboard-shortcuts';
  shortcuts.innerHTML = `
    <a href="/analytics" data-link class="surface-card shortcut-card"><span class="metric-icon blue"><i data-lucide="chart-no-axes-combined" aria-hidden="true"></i></span><div><strong>Explore analytics</strong><span>Find patterns in your datasets</span></div><i data-lucide="arrow-up-right" aria-hidden="true"></i></a>
    <a href="/reports" data-link class="surface-card shortcut-card"><span class="metric-icon amber"><i data-lucide="file-chart-column-increasing" aria-hidden="true"></i></span><div><strong>Create a report</strong><span>Export a clear PDF summary</span></div><i data-lucide="arrow-up-right" aria-hidden="true"></i></a>
  `;
  page.appendChild(shortcuts);

  const refreshIcons = renderIcons;
  const loadDashboard = async () => {
    try {
      const data = await api.getSystemStatus();
      const status = page.querySelector('#hero-system-status');
      const latency = page.querySelector('#hero-latency');
      if (status) status.textContent = data.status === 'operational' ? 'Operational' : data.status;
      if (latency) latency.textContent = `API check · ${data.latency_ms} ms`;

      const cards = [
        { label: 'Documents', value: data.total_documents, icon: 'files', tone: '' },
        { label: 'Vector embeddings', value: data.total_embeddings, icon: 'layers-3', tone: 'blue' },
        { label: 'Recent chats', value: data.recent_chats.length, icon: 'messages-square', tone: 'mint' },
        { label: 'Estimated tokens', value: data.estimated_tokens_used, icon: 'activity', tone: 'amber' },
      ];
      metrics.innerHTML = cards.map(card => `
        <div class="surface-card metric-card">
          <div class="metric-top"><span class="metric-icon ${card.tone}"><i data-lucide="${card.icon}" aria-hidden="true"></i></span><small>INSIGHTFORGE</small></div>
          <p>${card.label}</p><strong>${Number(card.value).toLocaleString()}</strong>
        </div>`).join('');

      const docs = page.querySelector('#recent-docs-list');
      if (docs) docs.innerHTML = data.recent_documents.length
        ? data.recent_documents.map((item: any) => `
            <a href="/documents" data-link class="feed-row">
              <span class="feed-icon"><i data-lucide="file-text" aria-hidden="true"></i></span>
              <span class="feed-row-copy"><strong>${escapeHtml(item.filename)}</strong><small>Added ${dateLabel(item.created_at)}</small></span>
              <span class="status-pill ${escapeHtml(item.status.toLowerCase())}">${escapeHtml(item.status)}</span>
            </a>`).join('')
        : '<div class="empty-feed">No documents yet. Upload one to get started.</div>';

      const chats = page.querySelector('#recent-chats-list');
      if (chats) chats.innerHTML = data.recent_chats.length
        ? data.recent_chats.map((item: any) => `
            <a href="/chat" data-link class="feed-row">
              <span class="feed-icon"><i data-lucide="message-square" aria-hidden="true"></i></span>
              <span class="feed-row-copy"><strong>${escapeHtml(item.title)}</strong><small>Started ${dateLabel(item.created_at)}</small></span>
              <i data-lucide="arrow-up-right" class="h-4 w-4 text-[hsl(var(--muted-foreground))]" aria-hidden="true"></i>
            </a>`).join('')
        : '<div class="empty-feed">Your conversations will appear here.</div>';
      refreshIcons();
    } catch {
      const status = page.querySelector('#hero-system-status');
      const latency = page.querySelector('#hero-latency');
      const dot = page.querySelector('#health-dot');
      if (status) status.textContent = 'Offline';
      if (latency) latency.textContent = 'Could not reach the API';
      if (dot) (dot as HTMLElement).style.background = '#ff9da6';
      metrics.innerHTML = '<div class="surface-card metric-card" style="grid-column:1/-1"><strong>Workspace unavailable</strong><p>Start the backend and refresh this page.</p></div>';
      const docs = page.querySelector('#recent-docs-list');
      const chats = page.querySelector('#recent-chats-list');
      if (docs) docs.innerHTML = '<div class="empty-feed">Documents could not be loaded.</div>';
      if (chats) chats.innerHTML = '<div class="empty-feed">Conversations could not be loaded.</div>';
    }
  };

  requestAnimationFrame(loadDashboard);
  return DashboardLayout(page);
}

const navigation = [
  { href: '/', label: 'Overview', icon: 'layout-dashboard' },
  { href: '/documents', label: 'Documents', icon: 'files' },
  { href: '/chat', label: 'AI Chat', icon: 'messages-square' },
  { href: '/analytics', label: 'Analytics', icon: 'chart-no-axes-combined' },
  { href: '/reports', label: 'Reports', icon: 'file-chart-column-increasing' },
];

export function Sidebar(): HTMLElement {
  const aside = document.createElement('aside');
  aside.className = 'app-sidebar';

  const links = navigation.map(({ href, label, icon }) => {
    const active = window.location.pathname === href;
    return `<a href="${href}" data-link class="sidebar-link${active ? ' is-active' : ''}" ${active ? 'aria-current="page"' : ''}>
      <i data-lucide="${icon}" aria-hidden="true"></i>
      <span>${label}</span>
    </a>`;
  }).join('');

  aside.innerHTML = `
    <a href="/" data-link class="sidebar-brand" aria-label="InsightForge AI home">
      <span class="brand-mark"><i data-lucide="sparkles" aria-hidden="true"></i></span>
      <span class="brand-copy"><strong>InsightForge</strong><small>INTELLIGENCE PLATFORM</small></span>
    </a>
    <div class="sidebar-section-label">WORKSPACE</div>
    <nav class="sidebar-nav" aria-label="Main navigation">${links}</nav>
    <div class="sidebar-bottom">
      <div class="sidebar-bottom-icon"><i data-lucide="orbit" aria-hidden="true"></i></div>
      <div><strong>Built for clarity</strong><span>Explore your data with confidence.</span></div>
    </div>
  `;
  return aside;
}

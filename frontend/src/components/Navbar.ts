import { toggleTheme } from '../theme';

const pageNames: Record<string, string> = {
  '/': 'Overview',
  '/documents': 'Documents',
  '/chat': 'AI Chat',
  '/analytics': 'Analytics',
  '/reports': 'Reports',
};

export function Navbar(): HTMLElement {
  const header = document.createElement('header');
  header.className = 'app-topbar';
  const pageName = pageNames[window.location.pathname] || 'Workspace';
  header.innerHTML = `
    <div class="topbar-leading">
      <span class="topbar-mobile-brand"><span class="brand-mark"><i data-lucide="sparkles" aria-hidden="true"></i></span> InsightForge</span>
      <div class="topbar-breadcrumb"><span>Workspace</span><i data-lucide="chevron-right" aria-hidden="true"></i><strong>${pageName}</strong></div>
    </div>
    <div class="topbar-actions">
      <span class="topbar-date">${new Date().toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })}</span>
      <span class="topbar-divider" aria-hidden="true"></span>
      <button class="icon-button theme-toggle" type="button" aria-label="Toggle color theme" title="Toggle color theme">
        <i data-lucide="moon" class="dark:hidden" aria-hidden="true"></i>
        <i data-lucide="sun" class="hidden dark:block" aria-hidden="true"></i>
      </button>
      <span class="topbar-avatar" aria-label="InsightForge workspace">IF</span>
    </div>
  `;
  header.querySelector<HTMLButtonElement>('.theme-toggle')?.addEventListener('click', toggleTheme);
  return header;
}

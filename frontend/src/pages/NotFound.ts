import { DashboardLayout } from '../layouts/DashboardLayout';

export function NotFound(): HTMLElement {
  const container = document.createElement('div');
  container.className = 'surface-card flex flex-col items-center justify-center min-h-[60vh] text-center p-8';
  
  container.innerHTML = `
    <span class="eyebrow">NAVIGATION</span>
    <h1 class="text-5xl font-extrabold tracking-tight mt-3 mb-2">Page not found</h1>
    <p class="text-sm text-[hsl(var(--muted-foreground))] mb-6">That page is not part of this workspace.</p>
    <a href="/" data-link class="primary-action">Back to overview</a>
  `;

  return DashboardLayout(container);
}

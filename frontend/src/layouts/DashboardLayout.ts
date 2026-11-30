import { Navbar } from '../components/Navbar';
import { Sidebar } from '../components/Sidebar';
import { renderIcons } from '../utils/icons';

export function DashboardLayout(content: HTMLElement): HTMLElement {
  const shell = document.createElement('div');
  shell.className = 'app-shell';
  shell.appendChild(Sidebar());

  const workspace = document.createElement('div');
  workspace.className = 'app-workspace';
  workspace.appendChild(Navbar());

  const main = document.createElement('main');
  main.className = 'app-main';
  main.appendChild(content);
  workspace.appendChild(main);
  shell.appendChild(workspace);

  requestAnimationFrame(renderIcons);
  return shell;
}

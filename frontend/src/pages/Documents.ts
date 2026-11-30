import { renderIcons } from '../utils/icons';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { Dropzone } from '../components/Dropzone';
import { api } from '../services/apiClient';
import { Toast } from '../components/Toast';
import { Spinner } from '../components/Spinner';
import { escapeHtml } from '../utils/escapeHtml';

export function Documents(): HTMLElement {
  const page = document.createElement('div');
  page.className = 'document-page';
  page.innerHTML = `
    <div class="page-heading">
      <span class="eyebrow"><i data-lucide="files" aria-hidden="true"></i> KNOWLEDGE BASE</span>
      <h1>Your documents</h1>
      <p>Upload files to make them searchable and available in AI Chat.</p>
    </div>
  `;

  const uploadPanel = document.createElement('section');
  uploadPanel.className = 'surface-card upload-panel';
  uploadPanel.innerHTML = '<div class="upload-panel-head"><h2>Add a document</h2><p>Files are processed in the background. Their status updates below.</p></div>';
  page.appendChild(uploadPanel);

  const listHeader = document.createElement('div');
  listHeader.className = 'list-panel-head';
  listHeader.innerHTML = '<h2>Uploaded files <span id="document-count"></span></h2><p>Your current knowledge sources</p>';
  page.appendChild(listHeader);

  const table = document.createElement('div');
  table.className = 'surface-card document-table-card';
  table.innerHTML = '<div class="p-10 flex justify-center"></div>';
  table.firstElementChild?.appendChild(Spinner('h-6 w-6 text-[hsl(var(--primary))]'));
  page.appendChild(table);

  let refreshTimer: number | undefined;
  const loadDocuments = async () => {
    window.clearTimeout(refreshTimer);
    try {
      const docs = await api.getDocuments();
      const count = page.querySelector('#document-count');
      if (count) count.textContent = `(${docs.length})`;
      if (docs.length === 0) {
        table.innerHTML = '<div class="empty-feed" style="padding:52px 20px">No documents yet. Upload your first file above.</div>';
        return;
      }
      table.innerHTML = `
        <div class="overflow-x-auto"><table>
          <thead><tr><th>File</th><th>Type</th><th>Size</th><th>Status</th><th>Uploaded</th></tr></thead>
          <tbody>${docs.map((doc: any) => `
            <tr>
              <td><span class="file-name-cell"><span class="file-type-icon"><i data-lucide="file-text" aria-hidden="true"></i></span>${escapeHtml(doc.filename)}</span></td>
              <td>${escapeHtml(doc.file_type)}</td>
              <td>${Number(doc.file_size_bytes).toLocaleString()} B</td>
              <td><div class="document-status"><span class="status-pill ${escapeHtml(doc.status.toLowerCase())}">${escapeHtml(doc.status)}</span>${doc.error_message ? `<small>${escapeHtml(doc.error_message)}</small>` : ''}${doc.status === 'Failed' ? `<button type="button" class="retry-link" data-retry-id="${Number(doc.id)}">Retry indexing</button>` : ''}</div></td>
              <td>${new Date(doc.created_at).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })}</td>
            </tr>`).join('')}</tbody>
        </table></div>`;
      renderIcons();
      table.querySelectorAll<HTMLButtonElement>('[data-retry-id]').forEach(button => {
        button.addEventListener('click', async () => {
          button.disabled = true;
          try {
            await api.retryDocument(Number(button.dataset.retryId));
            Toast('Indexing restarted.', 'success');
            await loadDocuments();
          } catch {
            button.disabled = false;
          }
        });
      });
      if (docs.some((doc: any) => doc.status === 'Uploaded' || doc.status === 'Processing')) {
        refreshTimer = window.setTimeout(() => {
          if (page.isConnected) loadDocuments();
        }, 3000);
      }
    } catch {
      table.innerHTML = '<div class="empty-feed" style="padding:45px 20px;color:#ba384f">Could not load documents. Check the backend connection.</div>';
    }
  };

  uploadPanel.appendChild(Dropzone({
    onFileSelect: async file => {
      Toast(`Uploading ${file.name}...`, 'info');
      try {
        await api.uploadDocument(file);
        Toast(`${file.name} uploaded. Processing has started.`, 'success');
        await loadDocuments();
      } catch {
        // The API client displays the error.
      }
    },
  }));

  requestAnimationFrame(loadDocuments);
  return DashboardLayout(page);
}

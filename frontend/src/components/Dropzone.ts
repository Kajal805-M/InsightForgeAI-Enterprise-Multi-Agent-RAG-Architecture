interface DropzoneProps {
  onFileSelect: (file: File) => void;
}

export function Dropzone({ onFileSelect }: DropzoneProps): HTMLElement {
  const container = document.createElement('div');
  container.className = 'dropzone';
  container.setAttribute('role', 'button');
  container.setAttribute('tabindex', '0');
  container.setAttribute('aria-label', 'Choose or drop a document to upload');
  container.innerHTML = `
    <span class="dropzone-icon"><i data-lucide="cloud-upload" aria-hidden="true"></i></span>
    <strong>Drop a file here or click to browse</strong>
    <p>PDF, DOCX, TXT, CSV, or XLSX</p>
    <input type="file" hidden accept=".pdf,.docx,.txt,.csv,.xlsx" aria-label="Choose a document">
  `;

  const input = container.querySelector<HTMLInputElement>('input')!;
  container.addEventListener('click', event => {
    if (event.target !== input) input.click();
  });
  container.addEventListener('keydown', event => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      input.click();
    }
  });
  input.addEventListener('change', () => {
    const file = input.files?.[0];
    if (file) onFileSelect(file);
    input.value = '';
  });
  container.addEventListener('dragover', event => {
    event.preventDefault();
    container.classList.add('is-dragging');
  });
  container.addEventListener('dragleave', event => {
    event.preventDefault();
    container.classList.remove('is-dragging');
  });
  container.addEventListener('drop', event => {
    event.preventDefault();
    container.classList.remove('is-dragging');
    const file = event.dataTransfer?.files?.[0];
    if (file) onFileSelect(file);
  });
  return container;
}

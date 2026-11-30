import { renderIcons } from '../utils/icons';
import { DashboardLayout } from '../layouts/DashboardLayout';
import type { ChatSession } from '../services/apiClient';
import { api, apiBaseUrl } from '../services/apiClient';
import { Button } from '../components/Button';
import { marked } from 'marked';
import DOMPurify from 'dompurify';
import { escapeHtml } from '../utils/escapeHtml';

export function Chat(): HTMLElement {
  const container = document.createElement('div');
  container.className = 'chat-page';

  let currentSessionId: number | null = null;
  let sessions: ChatSession[] = [];

  // ==========================================
  // SIDEBAR: Chat History
  // ==========================================
  const sidebar = document.createElement('div');
  sidebar.className = 'conversation-panel';
  
  const sidebarHeader = document.createElement('div');
  sidebarHeader.className = 'conversation-panel-header';
  sidebarHeader.innerHTML = '<h2>Conversations</h2>';
  
  const newChatBtn = Button({
    text: '<i data-lucide="plus" class="mr-1 h-3 w-3"></i> New chat',
    variant: 'primary',
    onClick: async () => {
      await startNewSession();
    }
  });
  sidebarHeader.appendChild(newChatBtn);
  sidebar.appendChild(sidebarHeader);

  const historyList = document.createElement('div');
  historyList.className = 'conversation-list';
  sidebar.appendChild(historyList);
  
  container.appendChild(sidebar);

  // ==========================================
  // MAIN AREA: Active Chat
  // ==========================================
  const mainChatArea = document.createElement('div');
  mainChatArea.className = 'chat-panel';
  
  // Header inside chat area
  const chatHeader = document.createElement('div');
  chatHeader.className = 'chat-panel-header';
  chatHeader.innerHTML = `
    <div class="flex items-center gap-3">
      <span class="metric-icon"><i data-lucide="sparkles" aria-hidden="true"></i></span>
      <div><h3 id="active-chat-title">New Chat Session</h3><p>Ask questions about your documents</p></div>
    </div>
    <span class="section-caption hidden sm:inline">AI ASSISTANT</span>
  `;
  mainChatArea.appendChild(chatHeader);

  // Messages Container
  const messagesContainer = document.createElement('div');
  messagesContainer.className = 'chat-messages';
  mainChatArea.appendChild(messagesContainer);

  // Input Area
  const inputContainer = document.createElement('form');
  inputContainer.className = 'chat-composer';
  
  const input = document.createElement('textarea');
  input.className = 'chat-input';
  input.placeholder = 'Message the assistant...';
  input.rows = 1;

  // Auto-resize textarea
  input.addEventListener('input', () => {
    input.style.height = 'auto';
    input.style.height = Math.min(input.scrollHeight, 128) + 'px';
  });
  
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      inputContainer.dispatchEvent(new Event('submit'));
    }
  });

  const submitBtn = Button({ text: '<i data-lucide="arrow-up" aria-hidden="true"></i>', type: 'submit', className: 'chat-send-button' });
  submitBtn.setAttribute('aria-label', 'Send message');
  inputContainer.appendChild(input);
  inputContainer.appendChild(submitBtn);
  mainChatArea.appendChild(inputContainer);
  
  container.appendChild(mainChatArea);

  // ==========================================
  // LOGIC & RENDERING
  // ==========================================

  const renderHistoryList = () => {
    historyList.innerHTML = '';
    if (sessions.length === 0) {
      historyList.innerHTML = `<div class="text-sm text-[hsl(var(--muted-foreground))] text-center py-4">No previous chats.</div>`;
      return;
    }
    
    sessions.forEach(session => {
      const item = document.createElement('div');
      const isActive = session.session_id === currentSessionId;
      item.className = `conversation-item${isActive ? ' is-active' : ''}`;
      
      const titleSpan = document.createElement('span');
      titleSpan.className = 'conversation-title';
      titleSpan.textContent = session.title;
      
      const actions = document.createElement('div');
      actions.className = 'conversation-actions';

      const renameBtn = document.createElement('button');
      renameBtn.className = 'conversation-rename';
      renameBtn.type = 'button';
      renameBtn.setAttribute('aria-label', `Rename ${session.title}`);
      renameBtn.title = 'Rename chat';
      renameBtn.innerHTML = '<i data-lucide="pencil" class="h-4 w-4"></i>';
      renameBtn.onclick = (e) => {
        e.stopPropagation();
        const editor = document.createElement('input');
        editor.className = 'conversation-title-editor';
        editor.type = 'text';
        editor.maxLength = 100;
        editor.value = session.title;
        editor.setAttribute('aria-label', 'Chat name');
        titleSpan.replaceWith(editor);
        renameBtn.hidden = true;
        editor.focus();
        editor.select();

        let saving = false;
        const save = async () => {
          if (saving) return;
          const title = editor.value.trim();
          if (!title) {
            editor.setCustomValidity('Enter a chat name.');
            editor.reportValidity();
            return;
          }
          if (title === session.title) {
            renderHistoryList();
            return;
          }
          saving = true;
          editor.disabled = true;
          try {
            const updated = await api.renameChatSession(session.session_id, title);
            session.title = updated.title;
            if (currentSessionId === session.session_id) updateActiveChatTitle(updated.title);
            renderHistoryList();
          } catch {
            saving = false;
            editor.disabled = false;
            editor.focus();
          }
        };
        editor.addEventListener('input', () => editor.setCustomValidity(''));
        editor.addEventListener('click', event => event.stopPropagation());
        editor.addEventListener('keydown', event => {
          event.stopPropagation();
          if (event.key === 'Enter') {
            event.preventDefault();
            void save();
          } else if (event.key === 'Escape') {
            renderHistoryList();
          }
        });
      };
      
      const delBtn = document.createElement('button');
      delBtn.className = 'conversation-delete';
      delBtn.setAttribute('aria-label', `Delete ${session.title}`);
      delBtn.innerHTML = `<i data-lucide="trash-2" class="h-4 w-4"></i>`;
      delBtn.onclick = async (e) => {
        e.stopPropagation();
        if (confirm('Are you sure you want to delete this chat?')) {
          await api.deleteChatSession(session.session_id);
          sessions = sessions.filter(s => s.session_id !== session.session_id);
          if (currentSessionId === session.session_id) {
            await startNewSession();
          } else {
            renderHistoryList();
          }
          renderIcons()
        }
      };
      
      actions.appendChild(renameBtn);
      actions.appendChild(delBtn);
      item.appendChild(titleSpan);
      item.appendChild(actions);
      
      item.onclick = async () => {
        if (currentSessionId !== session.session_id) {
          await loadSession(session.session_id, session.title);
        }
      };
      
      historyList.appendChild(item);
    });
    
    renderIcons()
  };

  const updateActiveChatTitle = (title: string) => {
    const titleEl = mainChatArea.querySelector('#active-chat-title');
    if (titleEl) titleEl.textContent = title;
  };

  const appendMessage = (sender: 'User' | 'AI', content: string = '', timestampStr?: string) => {
    const msgDiv = document.createElement('div');
    msgDiv.className = `chat-message ${sender === 'User' ? 'user' : 'assistant'}`;
    
    const bubbleWrapper = document.createElement('div');
    bubbleWrapper.className = 'chat-message-inner';
    
    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'prose prose-sm dark:prose-invert max-w-none [&>*:first-child]:mt-0 [&>*:last-child]:mb-0';
    if (content) {
      contentDiv.innerHTML = DOMPurify.sanitize(marked.parse(content) as string);
    }
    
    bubble.appendChild(contentDiv);
    bubbleWrapper.appendChild(bubble);
    
    const timeDiv = document.createElement('div');
    timeDiv.className = 'chat-time';
    
    let timeText = '';
    if (timestampStr) {
       const d = new Date(timestampStr);
       timeText = isNaN(d.getTime()) ? timestampStr : d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + ' · ' + d.toLocaleDateString();
    } else {
       const d = new Date();
       timeText = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + ' · ' + d.toLocaleDateString();
    }
    timeDiv.textContent = timeText;
    
    bubbleWrapper.appendChild(timeDiv);
    msgDiv.appendChild(bubbleWrapper);
    messagesContainer.appendChild(msgDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    return contentDiv;
  };

  const appendCitations = (contentDiv: HTMLElement, citations: string[]) => {
    const citationContainer = document.createElement('div');
    citationContainer.className = 'mt-4 pt-3 border-t border-[hsl(var(--border))] flex flex-wrap gap-2 items-center';
    
    const label = document.createElement('span');
    label.className = 'text-xs text-[hsl(var(--muted-foreground))] font-semibold mr-1';
    label.textContent = 'Sources:';
    citationContainer.appendChild(label);
    
    citations.forEach(c => {
      const pill = document.createElement('span');
      pill.className = 'inline-flex items-center px-2 py-1 rounded-md text-xs font-medium bg-[hsl(var(--background))] border text-[hsl(var(--muted-foreground))]';
      pill.innerHTML = '<i data-lucide="file-text" class="mr-1.5 h-3 w-3"></i> ';
      pill.appendChild(document.createTextNode(c));
      citationContainer.appendChild(pill);
    });
    
    contentDiv.parentElement!.appendChild(citationContainer);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
  };

  const loadSession = async (sessionId: number, title: string) => {
    currentSessionId = sessionId;
    updateActiveChatTitle(title);
    renderHistoryList(); // update active state in sidebar
    messagesContainer.innerHTML = '';
    
    try {
      const history = await api.getChatHistory(sessionId);
      if (history.length === 0) {
        appendMessage('AI', 'Hello! I am your Enterprise AI Assistant. How can I help you analyze your documents today?');
      } else {
        history.forEach(msg => {
          appendMessage(msg.sender, msg.content, msg.timestamp);
        });
      }
    } catch (e) {
      messagesContainer.innerHTML = '<span class="text-red-500 font-medium">Failed to load chat history.</span>';
    }
  };

  const startNewSession = async () => {
    const session = await api.createChatSession();
    sessions = [session, ...sessions];
    await loadSession(session.session_id, session.title);
  };

  const initChats = async () => {
    try {
      sessions = await api.getChatSessions();
      if (sessions.length > 0) {
        await loadSession(sessions[0].session_id, sessions[0].title);
      } else {
        await startNewSession();
      }
    } catch (e) {
      console.error(e);
      await startNewSession(); // Fallback if API fails
    }
    renderIcons()
  };

  // Submit Handler with SSE Streaming
  inputContainer.addEventListener('submit', async (e) => {
    e.preventDefault();
    const query = input.value.trim();
    if (!query || !currentSessionId) return;

    input.value = '';
    input.style.height = 'auto';
    submitBtn.disabled = true;

    appendMessage('User', query);
    
    // Auto-update title locally if it's new
    const currentSession = sessions.find(s => s.session_id === currentSessionId);
    if (currentSession && currentSession.title === 'New Chat Session') {
      currentSession.title = query.substring(0, 30) + (query.length > 30 ? '...' : '');
      updateActiveChatTitle(currentSession.title);
      renderHistoryList();
    }

    const aiContentDiv = appendMessage('AI', '');
    // Immediately show loading state to bypass DOMPurify stripping data-lucide attributes
    aiContentDiv.innerHTML = `<div class="animate-pulse flex items-center gap-2 text-[hsl(var(--primary))] font-medium"><i data-lucide="loader-2" class="animate-spin h-4 w-4"></i> System is Analyzing...</div>`;
    renderIcons()
    
    let aiFullContent = '';
    let sawAnswer = false;
    let sawError = false;
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 60000);
    
    try {
      const response = await fetch(`${apiBaseUrl}/chat/${currentSessionId}/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
        signal: controller.signal
      });

      if (!response.ok) throw new Error('Network response was not ok');
      const reader = response.body?.getReader();
      if (!reader) throw new Error('The response stream is unavailable');
      const decoder = new TextDecoder('utf-8');

      if (reader) {
        let buffer = '';
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n\n');
          buffer = lines.pop() || ''; 
          
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.substring(6));
                if (data.type === 'token') {
                  sawAnswer = true;
                  aiFullContent += data.content;
                  aiContentDiv.innerHTML = DOMPurify.sanitize(marked.parse(aiFullContent) as string);
                  messagesContainer.scrollTop = messagesContainer.scrollHeight;
                } else if (data.type === 'status') {
                  aiContentDiv.innerHTML = `<div class="animate-pulse flex items-center gap-2 text-[hsl(var(--primary))] font-medium"><i data-lucide="loader-2" class="animate-spin h-4 w-4"></i> ${escapeHtml(data.content)}</div>`;
                  renderIcons()
                  messagesContainer.scrollTop = messagesContainer.scrollHeight;
                } else if (data.type === 'citations') {
                  appendCitations(aiContentDiv, data.content);
                } else if (data.type === 'error') {
                  sawError = true;
                  aiContentDiv.textContent = `Error: ${data.content}`;
                  aiContentDiv.classList.add('text-red-500', 'font-medium');
                  messagesContainer.scrollTop = messagesContainer.scrollHeight;
                } else if (data.type === 'end' && !sawAnswer && !sawError) {
                  sawError = true;
                  aiContentDiv.textContent = 'No answer was returned. Please try again.';
                }
              } catch(e) {}
            }
          }
        }
      }
      if (!sawAnswer && !sawError) {
        aiContentDiv.textContent = 'The stream ended without an answer. Please try again.';
        aiContentDiv.classList.add('text-red-500', 'font-medium');
      }
    } catch (err) {
      aiContentDiv.textContent = controller.signal.aborted
        ? 'The request timed out. Please try again.'
        : 'Could not connect to the AI service. Check the backend logs.';
      aiContentDiv.classList.add('text-red-500', 'font-medium');
    } finally {
      window.clearTimeout(timeoutId);
      submitBtn.disabled = false;
      input.focus();
      renderIcons()
    }
  });

  // Init
  requestAnimationFrame(() => {
    initChats();
  });

  return DashboardLayout(container);
}

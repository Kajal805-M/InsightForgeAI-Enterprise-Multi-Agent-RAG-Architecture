import {
  createIcons,
  Activity, AlertCircle, ArrowUp, ArrowUpRight, CalendarOff,
  ChartNoAxesCombined, ChevronRight, CloudUpload, Code, Download,
  Eye, FileChartColumnIncreasing, FileText, Files, Info, Layers3,
  LayoutDashboard, Loader2, MessageCircle, MessagesSquare, Moon,
  Orbit, Plus, Sparkles, Sun, Trash2, Upload,
} from 'lucide';

const icons = {
  Activity, AlertCircle, ArrowUp, ArrowUpRight, CalendarOff,
  ChartNoAxesCombined, ChevronRight, CloudUpload, Code, Download,
  Eye, FileChartColumnIncreasing, FileText, Files, Info, Layers3,
  LayoutDashboard, Loader2, MessageCircle, MessagesSquare, Moon,
  Orbit, Plus, Sparkles, Sun, Trash2, Upload,
};

export function renderIcons(): void {
  createIcons({ icons });
}

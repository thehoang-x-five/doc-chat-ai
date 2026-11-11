import { lazy, Suspense, useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation, useOutletContext } from 'react-router-dom';
import { QueryClientProvider } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import { queryClient } from '@/lib/queryClient';
import { WorkspaceShell } from '@/components/workspace/WorkspaceShell';
import { WorkspaceProvider, useWorkspace } from '@/components/workspace/WorkspaceContext';
import { EmptyWorkspace } from '@/components/workspace/EmptyWorkspace';
import { StudyDock } from '@/components/workspace/StudyDock';
import type { StudyViewState } from '@/lib/workspaceStudy';
import { memorySettingsUrl, studyChatUrl } from '@/lib/workspaceModel';
import Header from '@/components/layout/Header';
import Toast from '@/components/common/Toast';
import { FloatingChatBubble } from '@/components/chat/FloatingChatBubble';
import { useToastQueue } from '@/hooks/useToastQueue';
import { I18nProvider } from '@/lib/i18n';
import { AuthProvider, useAuth } from '@/lib/auth';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import PersonalDisplay from '@/components/settings/PersonalDisplay';
import type { ToastMessage } from '@/types';

const authenticatedRouteLoaders = {
  settings: () => import('@/routes/Settings'),
  chat: () => import('@/routes/Chat'),
  knowledge: () => import('@/routes/KnowledgeBase'),
  aiConfig: () => import('@/routes/AIConfig'),
  analytics: () => import('@/routes/Analytics'),
  learning: () => import('@/routes/Learning'),
  transformations: () => import('@/routes/Transformations'),
};

const Settings = lazy(authenticatedRouteLoaders.settings);
const Agents = lazy(() => import('@/routes/Agents'));
const AgentDetail = lazy(() => import('@/routes/AgentDetail'));
const Chat = lazy(authenticatedRouteLoaders.chat);
const KnowledgeBase = lazy(authenticatedRouteLoaders.knowledge);
const Analytics = lazy(authenticatedRouteLoaders.analytics);
const Learning = lazy(authenticatedRouteLoaders.learning);
const Notebook = lazy(() => import('@/routes/Notebook'));
const Login = lazy(() => import('@/routes/Login'));
const AuthCallback = lazy(() => import('@/routes/AuthCallback'));
const NotFound = lazy(() => import('@/pages/NotFound'));

const RouteFallback = () => (
  <div className="flex min-h-[40vh] items-center justify-center" role="status" aria-live="polite">
    <span className="h-6 w-6 animate-spin rounded-full border-2 border-muted border-t-primary" />
    <span className="sr-only">Loading</span>
  </div>
);

const AuthenticatedRouteGate = ({ children }: { children: ReactNode }) => {
  return children;
};

const WorkspaceRouteRedirect = () => {
  return <Navigate to="/settings?section=workspaces" replace />;
};

function LegacyStudyRedirect() {
  const { search } = useLocation();
  return <Navigate to={studyChatUrl(search)} replace />;
}

function LegacyMemoryRedirect() {
  return <Navigate to={memorySettingsUrl(sessionStorage.getItem('memory-management-filter') === 'study')} replace />;
}

export type AppOutletContext = {
  searchQuery: string;
  setSearchQuery: (value: string) => void;
  pushToast: (toast: Omit<ToastMessage, 'id'>) => void;
  theme: 'light' | 'dark';
  setTheme: (theme: 'light' | 'dark') => void;
};

const AppLayout = () => {
  const [searchQuery, setSearchQuery] = useState('');
  const [theme, setTheme] = useState<'light' | 'dark'>(() =>
    localStorage.getItem('theme') === 'dark' ? 'dark' : 'light'
  );
  const { toasts, pushToast, removeToast } = useToastQueue();
  const location = useLocation();
  const { user } = useAuth();

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
    localStorage.setItem('theme', theme);
  }, [theme]);

  const layoutContext: AppOutletContext = useMemo(
    () => ({ searchQuery, setSearchQuery, pushToast, theme, setTheme }),
    [pushToast, searchQuery, theme]
  );

  return (
    <WorkspaceProvider key={user?.id}>
      <PersonalDisplay key={user?.id} />
      <WorkspaceShell workspaceControls={<Header compact
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          pushToast={pushToast}
        />}>
        <Outlet context={layoutContext} />
      </WorkspaceShell>
      <Toast toasts={toasts} removeToast={removeToast} />
      <FloatingChatBubble />
    </WorkspaceProvider>
  );
};

function PrincipalLayout() {
  const { user } = useAuth();
  return <AppLayout key={user?.id || 'anonymous'} />;
}

function LearningRuntime() {
  const context = useOutletContext<AppOutletContext>();
  const { pathname, search } = useLocation();
  const isChat = pathname === '/chat';
  const isLearning = pathname === '/learning' || pathname.startsWith('/learning/');
  const { workspaceId } = useWorkspace();
  const [visitedChat, setVisitedChat] = useState(isChat);
  useEffect(() => { if (isChat) setVisitedChat(true); }, [isChat]);
  const [visitedLearning, setVisitedLearning] = useState(isLearning);
  useEffect(() => { if (isLearning) setVisitedLearning(true); }, [isLearning]);
  const studyOpen = isChat && new URLSearchParams(search).get('study') === '1';
  const [viewerHost, setViewerHost] = useState<HTMLDivElement | null>(null);
  const [studyView, setStudyView] = useState<StudyViewState>({ hasTabs: false, active: false });
  const updateStudyView = useCallback((view: StudyViewState) => setStudyView(view), []);
  const resultActive = studyOpen && studyView.active;
  return <>
    <div hidden={!isChat} className="chat-learning-runtime" data-chat-runtime>
    <div className="study-center-workspace" data-study-center>
    <div ref={setViewerHost} className={`study-center-host${resultActive ? ' is-active' : ''}`} hidden={!studyOpen || !studyView.hasTabs} />
    <div className="study-chat-host" id="study-chat-panel" role={studyOpen && studyView.hasTabs ? 'tabpanel' : undefined} aria-labelledby={studyOpen && studyView.hasTabs ? 'study-chat-tab' : undefined} hidden={resultActive}>
      {workspaceId ? (isChat || visitedChat) && <Suspense fallback={<RouteFallback />}><Chat /></Suspense> : isChat && <EmptyWorkspace />}
    </div>
    </div>
    {workspaceId && studyOpen && <StudyDock key={workspaceId} viewerHost={viewerHost} onViewChange={updateStudyView} />}
    </div>
    <div hidden={!isLearning} className="learning-page-runtime" data-learning-runtime>
      {(isLearning || visitedLearning) && <Suspense fallback={<RouteFallback />}><Learning active={isLearning} /></Suspense>}
    </div>
    {!isChat && !isLearning && <Outlet context={context} />}
  </>;
}


const App = () => (
  <QueryClientProvider client={queryClient}>
    <I18nProvider>
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<RouteFallback />}>
            <Routes>
            {/* Auth routes (no sidebar, no protection) */}
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Login initialMode="register" />} />
            <Route path="/auth/callback" element={<AuthCallback />} />

            {/* Protected routes (with sidebar, require authentication) */}
            <Route element={
              <ProtectedRoute>
                <AuthenticatedRouteGate>
                  <PrincipalLayout />
                </AuthenticatedRouteGate>
              </ProtectedRoute>
            }>
              <Route element={<LearningRuntime />}>
              <Route path="/" element={<Navigate to="/chat" replace />} />
              <Route path="/dashboard" element={<Navigate to="/learning" replace />} />
              <Route path="/chat" element={null} />
              <Route path="/knowledge" element={<KnowledgeBase />} />
              <Route path="/transformations" element={<LegacyStudyRedirect />} />
              <Route path="/notebook" element={<Notebook />} />
              <Route path="/ai-config" element={<Navigate to="/settings?section=models" replace />} />
              <Route path="/account" element={<Navigate to="/settings" replace />} />
              <Route path="/users" element={<WorkspaceRouteRedirect />} />
              <Route path="/workspaces" element={<WorkspaceRouteRedirect />} />
              <Route path="/analytics" element={<Analytics />} />
              <Route path="/learning/*" element={null} />
              <Route path="/memory" element={<LegacyMemoryRedirect />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="/agents" element={<Agents />} />
              <Route path="/agents/:agentId" element={<AgentDetail />} />
              <Route path="/help" element={<Navigate to="/settings" replace />} />
              </Route>
            </Route>

            <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </I18nProvider>
  </QueryClientProvider>
);

export default App;

import { lazy, Suspense, useEffect, useMemo, useState, type ReactNode } from 'react';
import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom';
import { QueryClientProvider } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import { queryClient } from '@/lib/queryClient';
import Sidebar from '@/components/layout/Sidebar';
import Header from '@/components/layout/Header';
import Toast from '@/components/common/Toast';
import { FloatingChatBubble } from '@/components/chat/FloatingChatBubble';
import { useToastQueue } from '@/hooks/useToastQueue';
import { I18nProvider } from '@/lib/i18n';
import { AuthProvider, useAuth } from '@/lib/auth';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import type { ToastMessage } from '@/types';

const authenticatedRouteLoaders = {
  dashboard: () => import('@/routes/Dashboard'),
  settings: () => import('@/routes/Settings'),
  help: () => import('@/routes/Help'),
  chat: () => import('@/routes/Chat'),
  knowledge: () => import('@/routes/KnowledgeBase'),
  aiConfig: () => import('@/routes/AIConfig'),
  account: () => import('@/routes/Account'),
  users: () => import('@/routes/Users'),
  analytics: () => import('@/routes/Analytics'),
  memory: () => import('@/routes/MemoryManagement'),
  transformations: () => import('@/routes/Transformations'),
};

const Dashboard = lazy(authenticatedRouteLoaders.dashboard);
const Settings = lazy(authenticatedRouteLoaders.settings);
const Help = lazy(authenticatedRouteLoaders.help);
const Chat = lazy(authenticatedRouteLoaders.chat);
const KnowledgeBase = lazy(authenticatedRouteLoaders.knowledge);
const AIConfig = lazy(authenticatedRouteLoaders.aiConfig);
const Account = lazy(authenticatedRouteLoaders.account);
const Users = lazy(authenticatedRouteLoaders.users);
const Analytics = lazy(authenticatedRouteLoaders.analytics);
const MemoryManagement = lazy(authenticatedRouteLoaders.memory);
const Transformations = lazy(authenticatedRouteLoaders.transformations);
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
  const { isAuthenticated, user } = useAuth();
  const [routesReady, setRoutesReady] = useState(false);

  useEffect(() => {
    if (!isAuthenticated) return;
    let active = true;
    const accessibleLoaders = Object.entries(authenticatedRouteLoaders)
      .filter(([route]) => route !== 'users' || user?.role === 'admin')
      .map(([, loadRoute]) => loadRoute);
    void Promise.allSettled(
      accessibleLoaders.map((loadRoute) => loadRoute())
    ).then(() => {
      if (active) setRoutesReady(true);
    });
    return () => {
      active = false;
    };
  }, [isAuthenticated, user?.role]);

  return routesReady ? children : <RouteFallback />;
};

const WorkspaceRouteRedirect = () => {
  const { user } = useAuth();
  return <Navigate to={user?.role === 'admin' ? '/users' : '/dashboard'} replace />;
};

export type AppOutletContext = {
  searchQuery: string;
  setSearchQuery: (value: string) => void;
  pushToast: (toast: Omit<ToastMessage, 'id'>) => void;
};

const AppLayout = () => {
  const [collapsed, setCollapsed] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const { toasts, pushToast, removeToast } = useToastQueue();
  const location = useLocation();

  const layoutContext: AppOutletContext = useMemo(
    () => ({ searchQuery, setSearchQuery, pushToast }),
    [pushToast, searchQuery]
  );

  const toggleTheme = () => {
    document.documentElement.classList.toggle('dark');
  };

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      <Sidebar collapsed={collapsed} onToggle={() => setCollapsed((prev) => !prev)} />
      <div className="flex min-h-screen flex-1 flex-col">
        <Header
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          onToggleTheme={toggleTheme}
          pushToast={pushToast}
        />
        <main className="flex-1 overflow-y-auto bg-gradient-to-b from-background via-background to-muted/40">
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.18 }}
              className="mx-auto w-full max-w-[1600px] px-3 py-3 sm:px-3 lg:px-4"
            >
              <Outlet context={layoutContext} />
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
      <Toast toasts={toasts} removeToast={removeToast} />
      <FloatingChatBubble />
    </div>
  );
};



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
                  <AppLayout />
                </AuthenticatedRouteGate>
              </ProtectedRoute>
            }>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/chat" element={<Chat />} />
              <Route path="/knowledge" element={<KnowledgeBase />} />
              <Route path="/transformations" element={<Transformations />} />
              <Route path="/ai-config" element={<AIConfig />} />
              <Route path="/account" element={<Account />} />
              <Route path="/users" element={
                <ProtectedRoute requireRole="admin">
                  <Users />
                </ProtectedRoute>
              } />
              <Route path="/workspaces" element={<WorkspaceRouteRedirect />} />
              <Route path="/analytics" element={<Analytics />} />
              <Route path="/memory" element={<MemoryManagement />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="/help" element={<Help />} />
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

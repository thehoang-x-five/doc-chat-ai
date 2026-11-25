import { useEffect } from 'react';
import { Navigate, useSearchParams } from 'react-router-dom';
import { Activity, Bell, BriefcaseBusiness, ChevronRight, Cloud, KeyRound, Monitor, Server, Settings2, ShieldCheck, UserRound } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import AccountSettings from '@/components/settings/AccountSettings';
import WorkspaceSettings from '@/components/settings/WorkspaceSettings';
import AIConfig from '@/routes/AIConfig';
import AppearanceSettings from '@/components/settings/AppearanceSettings';
import NotificationSettings from '@/components/settings/NotificationSettings';
import AIExecutionDiagnostics from '@/components/settings/AIExecutionDiagnostics';
import { useAuth } from '@/lib/auth';
import '@/components/settings/settings.css';

const sections = ['profile', 'appearance', 'security', 'notifications', 'workspaces', 'models', 'accounts', 'keys', 'activity', 'system', 'ai-diagnostics'] as const;
type Section = typeof sections[number];

export default function Settings() {
  const { t, language } = useI18n();
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const requested = params.get('section');
  const section = sections.includes(requested as Section) && (requested !== 'ai-diagnostics' || user?.role === 'admin') ? requested as Section : 'profile';
  useEffect(() => { document.title = `${t.settings.title} · TheDocAI`; }, [t.settings.title]);
  if (requested === 'memory') return <Navigate to="/chat?memory=1" replace />;
  if (requested === 'agents') return <Navigate to="/agents" replace />;
  if (requested === 'archived') {
    const next = new URLSearchParams(params); next.delete('section'); next.set('archive', '1');
    return <Navigate to={`/chat?${next}`} replace />;
  }
  const items = [
    { key: 'profile', label: t.account.profile, icon: UserRound },
    { key: 'appearance', label: t.settings.appearance, icon: Monitor },
    { key: 'security', label: t.settings.security, icon: ShieldCheck },
    { key: 'notifications', label: t.header.notifications, icon: Bell },
    { key: 'workspaces', label: 'Workspace', icon: BriefcaseBusiness },
    { key: 'models', label: t.aiConfig.modelsSection, icon: Cloud },
    { key: 'accounts', label: t.aiConfig.cloudCodeSection, icon: Server },
    { key: 'keys', label: t.aiConfig.apiKeysSection, icon: KeyRound },
    { key: 'activity', label: t.settings.recentActivity, icon: Activity },
    { key: 'system', label: language === 'vi' ? 'Kết nối hệ thống' : 'System connection', icon: Settings2 },
    { key: 'ai-diagnostics', label: language === 'vi' ? 'Giám sát AI' : 'AI Diagnostics', icon: Activity },
  ] as const;
  const current = items.find(item => item.key === section)!;
  const visibleItems = items.filter(item => item.key !== 'ai-diagnostics' || user?.role === 'admin');
  return <div className="settings-workspace" data-settings-workspace>
    <header className="settings-page-header"><Settings2 size={17} /><span>{t.settings.title}</span><ChevronRight size={14} /><h1>{current.label}</h1></header>
    <div className="settings-split">
      <nav className="settings-navigation" aria-label={t.settings.title}>
        {visibleItems.map(({ key, label, icon: Icon }) => <div key={key}>{['profile', 'models', 'activity'].includes(key) && <p className="settings-nav-group">{key === 'profile' ? language === 'vi' ? 'Cá nhân' : 'Personal' : key === 'models' ? 'AI & model' : language === 'vi' ? 'Dữ liệu & hệ thống' : 'Data & system'}</p>}<button type="button" aria-current={section === key ? 'page' : undefined} data-settings-section={key} onClick={() => { const next = new URLSearchParams(params); next.set('section', key); setParams(next); }}><Icon size={16} /><span>{label}</span></button></div>)}
      </nav>
      <main className="settings-detail" aria-label={current.label}>
        {section === 'ai-diagnostics' ? <AIExecutionDiagnostics key={user?.id} /> : section === 'appearance' ? <AppearanceSettings /> : section === 'notifications' ? <NotificationSettings /> : section === 'workspaces' ? <WorkspaceSettings /> : ['models', 'accounts', 'keys'].includes(section) ? <AIConfig section={section as 'models' | 'accounts' | 'keys'} /> : <AccountSettings section={section} />}
      </main>
    </div>
  </div>;
}

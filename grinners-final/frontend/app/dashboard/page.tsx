'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore, useAppStore } from '@/lib/store';
import { dashboardApi, projectsApi, DashboardStats, Project } from '@/lib/api';
import { 
  LayoutDashboard, FolderKanban, BarChart3, Sparkles, 
  Plus, ArrowRight, TrendingUp, Users, FileText, 
  Settings, LogOut, Menu, X, ChevronRight,
  Globe, Zap, Target, Calendar, Brain
} from 'lucide-react';
import { toast } from 'sonner';

export default function DashboardPage() {
  const router = useRouter();
  const { user, isAuthenticated, logout } = useAuthStore();
  const { sidebarOpen, toggleSidebar } = useAppStore();
  
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showNewProject, setShowNewProject] = useState(false);
  const [newProject, setNewProject] = useState({ name: '', website_url: '', template: 'general' });

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }
    loadDashboard();
  }, [isAuthenticated]);

  const loadDashboard = async () => {
    try {
      const [statsData, projectsData] = await Promise.all([
        dashboardApi.getStats(),
        projectsApi.list()
      ]);
      setStats(statsData);
      setProjects(projectsData);
    } catch (error) {
      console.error('Failed to load dashboard:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateProject = async () => {
    if (!newProject.name || !newProject.website_url) {
      toast.error('Please fill in all required fields');
      return;
    }

    try {
      const project = await projectsApi.create(newProject);
      setProjects([project, ...projects]);
      setShowNewProject(false);
      setNewProject({ name: '', website_url: '', template: 'general' });
      toast.success('Project created successfully!');
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to create project');
    }
  };

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-dark flex items-center justify-center">
        <div className="animate-spin w-12 h-12 border-4 border-violet-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-dark flex">
      {/* Sidebar */}
      <aside className={`fixed lg:static inset-y-0 left-0 z-50 w-64 bg-slate-900/95 backdrop-blur-xl border-r border-slate-800 transform transition-transform duration-300 ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}>
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center gap-3 p-6 border-b border-slate-800">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-600 to-pink-600 flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-bold text-white">Grinners AI</h1>
              <p className="text-xs text-slate-400">Marketing Intelligence</p>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 p-4 space-y-2">
            <NavItem icon={<LayoutDashboard />} label="Dashboard" active />
            <NavItem icon={<FolderKanban />} label="Projects" />
            <NavItem icon={<BarChart3 />} label="Analytics" />
            <NavItem icon={<FileText />} label="Content" />
            <NavItem icon={<Brain />} label="AI Chat" />
            <NavItem icon={<Calendar />} label="Calendar" />
            
            {user?.role === 'superadmin' && (
              <>
                <div className="pt-4 pb-2">
                  <p className="text-xs font-medium text-slate-500 uppercase tracking-wider px-3">Admin</p>
                </div>
                <NavItem icon={<Users />} label="Users" href="/admin" />
              </>
            )}
          </nav>

          {/* User */}
          <div className="p-4 border-t border-slate-800">
            <div className="flex items-center gap-3 p-3 rounded-xl bg-slate-800/50">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-violet-600 to-pink-600 flex items-center justify-center text-white font-semibold">
                {user?.name?.charAt(0) || user?.email?.charAt(0) || 'U'}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-white truncate">{user?.name || user?.email}</p>
                <p className="text-xs text-slate-400">{user?.role}</p>
              </div>
              <button onClick={handleLogout} className="p-2 text-slate-400 hover:text-white transition-colors">
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </aside>

      {/* Overlay for mobile */}
      {sidebarOpen && (
        <div className="fixed inset-0 bg-black/50 z-40 lg:hidden" onClick={toggleSidebar} />
      )}

      {/* Main Content */}
      <main className="flex-1 overflow-auto">
        {/* Header */}
        <header className="sticky top-0 z-30 bg-slate-950/80 backdrop-blur-xl border-b border-slate-800 px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <button onClick={toggleSidebar} className="lg:hidden p-2 text-slate-400 hover:text-white">
                <Menu className="w-5 h-5" />
              </button>
              <div>
                <h1 className="text-xl font-semibold text-white">Welcome back, {user?.name || 'User'}!</h1>
                <p className="text-sm text-slate-400">Here's what's happening with your marketing</p>
              </div>
            </div>
            <button
              onClick={() => setShowNewProject(true)}
              className="btn-gradient px-4 py-2 rounded-xl text-white font-medium flex items-center gap-2"
            >
              <Plus className="w-4 h-4" />
              New Project
            </button>
          </div>
        </header>

        <div className="p-6 space-y-6">
          {/* Stats Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              icon={<FolderKanban className="w-5 h-5" />}
              label="Total Projects"
              value={stats?.stats.projects || 0}
              color="violet"
            />
            <StatCard
              icon={<BarChart3 className="w-5 h-5" />}
              label="Analyses Run"
              value={stats?.stats.analyses || 0}
              color="pink"
            />
            <StatCard
              icon={<FileText className="w-5 h-5" />}
              label="Content Generated"
              value={stats?.stats.content_generated || 0}
              color="cyan"
            />
            <StatCard
              icon={<Zap className="w-5 h-5" />}
              label="Quota Used"
              value={`${stats?.stats.quota_used || 0}/${stats?.stats.quota_limit || 100}`}
              color="amber"
              progress={(stats?.stats.quota_used || 0) / (stats?.stats.quota_limit || 100) * 100}
            />
          </div>

          {/* Projects Section */}
          <div className="glass rounded-2xl p-6">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-lg font-semibold text-white">Recent Projects</h2>
              <button className="text-sm text-violet-400 hover:text-violet-300 flex items-center gap-1">
                View All <ChevronRight className="w-4 h-4" />
              </button>
            </div>

            {projects.length === 0 ? (
              <div className="text-center py-12">
                <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-slate-800 flex items-center justify-center">
                  <FolderKanban className="w-8 h-8 text-slate-500" />
                </div>
                <p className="text-slate-400 mb-4">No projects yet</p>
                <button
                  onClick={() => setShowNewProject(true)}
                  className="btn-gradient px-4 py-2 rounded-xl text-white text-sm"
                >
                  Create Your First Project
                </button>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {projects.slice(0, 6).map((project) => (
                  <ProjectCard key={project.id} project={project} />
                ))}
              </div>
            )}
          </div>

          {/* Recent Analyses */}
          {stats?.recent_analyses && stats.recent_analyses.length > 0 && (
            <div className="glass rounded-2xl p-6">
              <h2 className="text-lg font-semibold text-white mb-6">Recent Analyses</h2>
              <div className="space-y-3">
                {stats.recent_analyses.map((analysis) => (
                  <div
                    key={analysis.id}
                    className="flex items-center justify-between p-4 rounded-xl bg-slate-800/50 hover:bg-slate-800 transition-colors cursor-pointer"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-xl bg-slate-700 flex items-center justify-center">
                        <Globe className="w-5 h-5 text-slate-400" />
                      </div>
                      <div>
                        <p className="text-white font-medium">{analysis.domain}</p>
                        <p className="text-xs text-slate-400">
                          {new Date(analysis.created_at).toLocaleDateString()}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      {analysis.seo_score && (
                        <div className={`text-lg font-bold ${getScoreColor(analysis.seo_score)}`}>
                          {analysis.seo_score}
                        </div>
                      )}
                      <span className={`px-2 py-1 rounded-lg text-xs font-medium ${
                        analysis.status === 'completed' ? 'bg-emerald-500/20 text-emerald-400' :
                        analysis.status === 'running' ? 'bg-amber-500/20 text-amber-400' :
                        'bg-slate-500/20 text-slate-400'
                      }`}>
                        {analysis.status}
                      </span>
                      <ArrowRight className="w-4 h-4 text-slate-500" />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </main>

      {/* New Project Modal */}
      {showNewProject && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70">
          <div className="glass rounded-2xl p-6 w-full max-w-md">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-xl font-semibold text-white">New Project</h2>
              <button onClick={() => setShowNewProject(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">Project Name</label>
                <input
                  type="text"
                  value={newProject.name}
                  onChange={(e) => setNewProject({ ...newProject, name: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700 text-white focus:outline-none focus:ring-2 focus:ring-violet-500"
                  placeholder="My Website"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">Website URL</label>
                <input
                  type="text"
                  value={newProject.website_url}
                  onChange={(e) => setNewProject({ ...newProject, website_url: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700 text-white focus:outline-none focus:ring-2 focus:ring-violet-500"
                  placeholder="example.com"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">Business Type</label>
                <select
                  value={newProject.template}
                  onChange={(e) => setNewProject({ ...newProject, template: e.target.value })}
                  className="w-full px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700 text-white focus:outline-none focus:ring-2 focus:ring-violet-500"
                >
                  <option value="general">General Business</option>
                  <option value="saas">SaaS / Software</option>
                  <option value="ecommerce">E-Commerce</option>
                  <option value="local">Local Business</option>
                  <option value="agency">Agency</option>
                  <option value="course">Online Course / Education</option>
                </select>
              </div>

              <button
                onClick={handleCreateProject}
                className="w-full py-3 rounded-xl btn-gradient text-white font-semibold"
              >
                Create Project
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// Helper Components
function NavItem({ icon, label, active = false, href = '#' }: { icon: React.ReactNode; label: string; active?: boolean; href?: string }) {
  return (
    <a
      href={href}
      className={`flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all ${
        active
          ? 'bg-violet-600/20 text-violet-400'
          : 'text-slate-400 hover:text-white hover:bg-slate-800'
      }`}
    >
      {icon}
      <span className="font-medium">{label}</span>
    </a>
  );
}

function StatCard({ icon, label, value, color, progress }: { icon: React.ReactNode; label: string; value: number | string; color: string; progress?: number }) {
  const colors: Record<string, string> = {
    violet: 'from-violet-600 to-violet-800',
    pink: 'from-pink-600 to-pink-800',
    cyan: 'from-cyan-600 to-cyan-800',
    amber: 'from-amber-600 to-amber-800',
  };

  return (
    <div className="glass rounded-2xl p-5">
      <div className="flex items-center gap-3 mb-3">
        <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${colors[color]} flex items-center justify-center text-white`}>
          {icon}
        </div>
        <span className="text-slate-400 text-sm">{label}</span>
      </div>
      <p className="text-2xl font-bold text-white">{value}</p>
      {progress !== undefined && (
        <div className="mt-3 h-1.5 bg-slate-700 rounded-full overflow-hidden">
          <div
            className={`h-full bg-gradient-to-r ${colors[color]} rounded-full`}
            style={{ width: `${Math.min(progress, 100)}%` }}
          />
        </div>
      )}
    </div>
  );
}

function ProjectCard({ project }: { project: Project }) {
  return (
    <div className="p-4 rounded-xl bg-slate-800/50 hover:bg-slate-800 transition-all cursor-pointer card-hover">
      <div className="flex items-center gap-3 mb-3">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-600 to-pink-600 flex items-center justify-center">
          <Globe className="w-5 h-5 text-white" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-white font-medium truncate">{project.name}</p>
          <p className="text-xs text-slate-400 truncate">{project.website_url}</p>
        </div>
      </div>
      <div className="flex items-center justify-between">
        <span className={`px-2 py-1 rounded-lg text-xs font-medium ${
          project.status === 'active' ? 'bg-emerald-500/20 text-emerald-400' :
          'bg-slate-500/20 text-slate-400'
        }`}>
          {project.template}
        </span>
        <ArrowRight className="w-4 h-4 text-slate-500" />
      </div>
    </div>
  );
}

function getScoreColor(score: number): string {
  if (score >= 90) return 'text-emerald-400';
  if (score >= 70) return 'text-green-400';
  if (score >= 50) return 'text-yellow-400';
  if (score >= 30) return 'text-orange-400';
  return 'text-red-400';
}

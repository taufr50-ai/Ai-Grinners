'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '@/lib/store';
import { Sparkles, ArrowRight, BarChart3, Target, Zap, Globe, Brain, FileText } from 'lucide-react';

export default function HomePage() {
  const router = useRouter();
  const { isAuthenticated } = useAuthStore();

  useEffect(() => {
    // Auto-redirect if authenticated
    if (isAuthenticated) {
      router.push('/dashboard');
    }
  }, [isAuthenticated]);

  return (
    <div className="min-h-screen bg-gradient-dark">
      {/* Background Effects */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[600px] bg-violet-500/20 rounded-full blur-[120px]" />
        <div className="absolute bottom-0 left-0 w-[600px] h-[600px] bg-pink-500/10 rounded-full blur-[120px]" />
      </div>

      {/* Header */}
      <header className="relative z-10 border-b border-slate-800/50">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-600 to-pink-600 flex items-center justify-center">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              <span className="text-xl font-bold text-white">Grinners AI</span>
            </div>
            <button
              onClick={() => router.push('/login')}
              className="btn-gradient px-5 py-2.5 rounded-xl text-white font-medium flex items-center gap-2"
            >
              Get Started <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative z-10 max-w-7xl mx-auto px-6 py-24 text-center">
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-violet-500/10 border border-violet-500/20 text-violet-400 text-sm font-medium mb-8">
          <Zap className="w-4 h-4" />
          Powered by Gemini 2.5 Flash AI
        </div>
        
        <h1 className="text-5xl md:text-7xl font-bold text-white mb-6 leading-tight">
          AI-Powered
          <br />
          <span className="gradient-text">Marketing Intelligence</span>
        </h1>
        
        <p className="text-xl text-slate-400 max-w-2xl mx-auto mb-10">
          Transform your marketing strategy with deep AI analysis. Get actionable insights, 
          competitor intelligence, and growth roadmaps in minutes.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
          <button
            onClick={() => router.push('/login')}
            className="btn-gradient px-8 py-4 rounded-xl text-white font-semibold text-lg flex items-center gap-2"
          >
            Start Free Analysis <ArrowRight className="w-5 h-5" />
          </button>
          <button className="px-8 py-4 rounded-xl border border-slate-700 text-slate-300 font-medium hover:bg-slate-800 transition-colors">
            Watch Demo
          </button>
        </div>
      </section>

      {/* Features Grid */}
      <section className="relative z-10 max-w-7xl mx-auto px-6 py-24">
        <div className="text-center mb-16">
          <h2 className="text-3xl md:text-4xl font-bold text-white mb-4">
            Everything You Need to Dominate Marketing
          </h2>
          <p className="text-slate-400 max-w-2xl mx-auto">
            Comprehensive marketing intelligence platform powered by advanced AI
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          <FeatureCard
            icon={<BarChart3 className="w-6 h-6" />}
            title="SEO Analysis"
            description="Deep technical SEO audit with actionable recommendations and priority scoring"
            color="violet"
          />
          <FeatureCard
            icon={<Target className="w-6 h-6" />}
            title="SWOT Analysis"
            description="AI-generated strengths, weaknesses, opportunities, and threats analysis"
            color="pink"
          />
          <FeatureCard
            icon={<Globe className="w-6 h-6" />}
            title="Competitor Intel"
            description="Track competitors, analyze their strategies, and find ways to beat them"
            color="cyan"
          />
          <FeatureCard
            icon={<Brain className="w-6 h-6" />}
            title="Blue Ocean Strategy"
            description="Discover untapped market opportunities and uncontested market space"
            color="indigo"
          />
          <FeatureCard
            icon={<FileText className="w-6 h-6" />}
            title="Content Strategy"
            description="AI-powered content calendars, blog ideas, and social media posts"
            color="emerald"
          />
          <FeatureCard
            icon={<Zap className="w-6 h-6" />}
            title="90-Day Roadmap"
            description="Structured growth plan with weekly tasks, OKRs, and experiments"
            color="amber"
          />
        </div>
      </section>

      {/* CTA Section */}
      <section className="relative z-10 max-w-4xl mx-auto px-6 py-24 text-center">
        <div className="glass rounded-3xl p-12">
          <h2 className="text-3xl md:text-4xl font-bold text-white mb-4">
            Ready to Transform Your Marketing?
          </h2>
          <p className="text-slate-400 mb-8 max-w-xl mx-auto">
            Join thousands of marketers using AI to gain competitive advantage
          </p>
          <button
            onClick={() => router.push('/login')}
            className="btn-gradient px-10 py-4 rounded-xl text-white font-semibold text-lg"
          >
            Get Started Free
          </button>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-slate-800/50 py-8">
        <div className="max-w-7xl mx-auto px-6 text-center">
          <p className="text-slate-500 text-sm">
            © 2025 Grinners AI. Powered by Google Gemini.
          </p>
        </div>
      </footer>
    </div>
  );
}

function FeatureCard({ icon, title, description, color }: { icon: React.ReactNode; title: string; description: string; color: string }) {
  const colors: Record<string, string> = {
    violet: 'from-violet-600 to-violet-800',
    pink: 'from-pink-600 to-pink-800',
    cyan: 'from-cyan-600 to-cyan-800',
    indigo: 'from-indigo-600 to-indigo-800',
    emerald: 'from-emerald-600 to-emerald-800',
    amber: 'from-amber-600 to-amber-800',
  };

  return (
    <div className="glass rounded-2xl p-6 card-hover">
      <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${colors[color]} flex items-center justify-center text-white mb-4`}>
        {icon}
      </div>
      <h3 className="text-lg font-semibold text-white mb-2">{title}</h3>
      <p className="text-slate-400 text-sm">{description}</p>
    </div>
  );
}

/**
 * ============================================
 * GRINNERS AI - Global Store (Zustand)
 * ============================================
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { User, Project, AnalysisResult } from './api';

// ==================== AUTH STORE ====================

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  
  setUser: (user: User | null) => void;
  setToken: (token: string | null) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: true,
      
      setUser: (user) => set({ user, isAuthenticated: !!user, isLoading: false }),
      setToken: (token) => {
        if (token) {
          localStorage.setItem('token', token);
        } else {
          localStorage.removeItem('token');
        }
        set({ token, isAuthenticated: !!token });
      },
      logout: () => {
        localStorage.removeItem('token');
        set({ user: null, token: null, isAuthenticated: false });
      },
    }),
    {
      name: 'grinners-auth',
      partialize: (state) => ({ token: state.token }),
    }
  )
);

// ==================== APP STORE ====================

interface AppState {
  // Theme
  theme: 'dark' | 'light';
  setTheme: (theme: 'dark' | 'light') => void;
  toggleTheme: () => void;
  
  // Language
  language: 'en' | 'ar' | 'fr' | 'es';
  setLanguage: (lang: 'en' | 'ar' | 'fr' | 'es') => void;
  
  // Sidebar
  sidebarOpen: boolean;
  toggleSidebar: () => void;
  
  // Current project
  currentProject: Project | null;
  setCurrentProject: (project: Project | null) => void;
  
  // Current analysis
  currentAnalysis: AnalysisResult | null;
  setCurrentAnalysis: (analysis: AnalysisResult | null) => void;
  
  // Loading states
  globalLoading: boolean;
  setGlobalLoading: (loading: boolean) => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      // Theme
      theme: 'dark',
      setTheme: (theme) => set({ theme }),
      toggleTheme: () => set((state) => ({ theme: state.theme === 'dark' ? 'light' : 'dark' })),
      
      // Language
      language: 'en',
      setLanguage: (language) => set({ language }),
      
      // Sidebar
      sidebarOpen: true,
      toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
      
      // Current project
      currentProject: null,
      setCurrentProject: (currentProject) => set({ currentProject }),
      
      // Current analysis
      currentAnalysis: null,
      setCurrentAnalysis: (currentAnalysis) => set({ currentAnalysis }),
      
      // Loading
      globalLoading: false,
      setGlobalLoading: (globalLoading) => set({ globalLoading }),
    }),
    {
      name: 'grinners-app',
      partialize: (state) => ({ 
        theme: state.theme, 
        language: state.language,
        sidebarOpen: state.sidebarOpen 
      }),
    }
  )
);

// ==================== ANALYSIS STORE ====================

interface AnalysisState {
  // Analysis in progress
  runningAnalysis: {
    id: number;
    stage: string;
    progress: number;
  } | null;
  
  setRunningAnalysis: (analysis: { id: number; stage: string; progress: number } | null) => void;
  updateProgress: (stage: string, progress: number) => void;
  
  // Analysis history
  recentAnalyses: AnalysisResult[];
  addAnalysis: (analysis: AnalysisResult) => void;
}

export const useAnalysisStore = create<AnalysisState>((set) => ({
  runningAnalysis: null,
  
  setRunningAnalysis: (runningAnalysis) => set({ runningAnalysis }),
  updateProgress: (stage, progress) => set((state) => ({
    runningAnalysis: state.runningAnalysis 
      ? { ...state.runningAnalysis, stage, progress }
      : null
  })),
  
  recentAnalyses: [],
  addAnalysis: (analysis) => set((state) => ({
    recentAnalyses: [analysis, ...state.recentAnalyses.slice(0, 9)]
  })),
}));

// ==================== TRANSLATIONS ====================

type TranslationKey = string;

const translations: Record<string, Record<TranslationKey, string>> = {
  en: {
    // Common
    'common.loading': 'Loading...',
    'common.save': 'Save',
    'common.cancel': 'Cancel',
    'common.delete': 'Delete',
    'common.edit': 'Edit',
    'common.back': 'Back',
    'common.next': 'Next',
    'common.done': 'Done',
    
    // Auth
    'auth.login': 'Login',
    'auth.logout': 'Logout',
    'auth.email': 'Email',
    'auth.password': 'Password',
    'auth.loginButton': 'Sign In',
    
    // Dashboard
    'dashboard.title': 'Dashboard',
    'dashboard.welcome': 'Welcome back',
    'dashboard.projects': 'Projects',
    'dashboard.analyses': 'Analyses',
    'dashboard.quota': 'Quota',
    
    // Analysis
    'analysis.start': 'Start Analysis',
    'analysis.analyzing': 'Analyzing...',
    'analysis.complete': 'Analysis Complete',
    'analysis.failed': 'Analysis Failed',
    
    // Projects
    'projects.title': 'My Projects',
    'projects.create': 'New Project',
    'projects.empty': 'No projects yet',
    
    // Report tabs
    'tabs.executive': 'Executive Summary',
    'tabs.business': 'Business Intel',
    'tabs.seo': 'SEO & Keywords',
    'tabs.competitors': 'Competitors',
    'tabs.content': 'Content Strategy',
    'tabs.calendar': 'Content Calendar',
    'tabs.roadmap': '90-Day Roadmap',
    'tabs.swot': 'SWOT Analysis',
    'tabs.blueocean': 'Blue Ocean',
    
    // Content
    'content.title': 'Content Generator',
    'content.generate': 'Generate',
    
    // Visuals
    'visual.title': 'Visual Generator',
    'visual.generate': 'Generate',
  },
  
  ar: {
    // Common
    'common.loading': 'جاري التحميل...',
    'common.save': 'حفظ',
    'common.cancel': 'إلغاء',
    'common.delete': 'حذف',
    'common.edit': 'تعديل',
    'common.back': 'رجوع',
    'common.next': 'التالي',
    'common.done': 'تم',
    
    // Auth
    'auth.login': 'تسجيل الدخول',
    'auth.logout': 'تسجيل الخروج',
    'auth.email': 'البريد الإلكتروني',
    'auth.password': 'كلمة المرور',
    'auth.loginButton': 'دخول',
    
    // Dashboard
    'dashboard.title': 'لوحة التحكم',
    'dashboard.welcome': 'مرحباً بعودتك',
    'dashboard.projects': 'المشاريع',
    'dashboard.analyses': 'التحليلات',
    'dashboard.quota': 'الحصة',
    
    // Analysis
    'analysis.start': 'بدء التحليل',
    'analysis.analyzing': 'جاري التحليل...',
    'analysis.complete': 'اكتمل التحليل',
    'analysis.failed': 'فشل التحليل',
    
    // Projects
    'projects.title': 'مشاريعي',
    'projects.create': 'مشروع جديد',
    'projects.empty': 'لا توجد مشاريع بعد',
    
    // Report tabs
    'tabs.executive': 'الملخص التنفيذي',
    'tabs.business': 'ذكاء الأعمال',
    'tabs.seo': 'SEO والكلمات المفتاحية',
    'tabs.competitors': 'المنافسون',
    'tabs.content': 'استراتيجية المحتوى',
    'tabs.calendar': 'تقويم المحتوى',
    'tabs.roadmap': 'خطة 90 يوم',
    'tabs.swot': 'تحليل SWOT',
    'tabs.blueocean': 'المحيط الأزرق',
    
    // Content
    'content.title': 'مولد المحتوى',
    'content.generate': 'توليد',
    
    // Visuals
    'visual.title': 'مولد الصور',
    'visual.generate': 'توليد',
  },
};

export const useTranslation = () => {
  const language = useAppStore((state) => state.language);
  
  const t = (key: TranslationKey): string => {
    return translations[language]?.[key] || translations['en'][key] || key;
  };
  
  const direction = language === 'ar' ? 'rtl' : 'ltr';
  
  return { t, language, direction };
};

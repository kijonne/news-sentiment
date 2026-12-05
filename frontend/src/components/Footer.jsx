import { Link } from 'react-router-dom';
import { ShieldCheck, Mail } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="border-t border-slate-200/80 dark:border-slate-700/80 bg-white/70 dark:bg-slate-900/70 backdrop-blur">
      <div className="mx-auto flex max-w-[1600px] flex-col items-center justify-between gap-4 px-4 py-6 sm:flex-row sm:px-6 lg:px-8">
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <ShieldCheck aria-hidden="true" className="h-4 w-4 text-emerald-600" />
          <span>© 2026 MoodNews</span>
        </div>

        <nav className="flex flex-wrap items-center justify-center gap-x-4 gap-y-2 text-xs text-slate-500" aria-label="Юридические ссылки">
          <Link
            to="/privacy"
            className="transition-colors hover:text-slate-800 dark:hover:text-slate-300"
          >
            Политика конфиденциальности
          </Link>
          <span className="hidden sm:inline text-slate-300">|</span>
          <Link
            to="/terms"
            className="transition-colors hover:text-slate-800 dark:hover:text-slate-300"
          >
            Пользовательское соглашение
          </Link>
          <span className="hidden sm:inline text-slate-300">|</span>
          <Link
            to="/copyright"
            className="transition-colors hover:text-slate-800 dark:hover:text-slate-300"
          >
            Правообладателям
          </Link>
          <span className="hidden sm:inline text-slate-300">|</span>
          <a
            href="mailto:support@mynewssite.ru"
            className="inline-flex items-center gap-1 transition-colors hover:text-slate-800 dark:hover:text-slate-300"
          >
            <Mail aria-hidden="true" className="h-3 w-3" />
            Контакты
          </a>
        </nav>
      </div>
    </footer>
  );
}

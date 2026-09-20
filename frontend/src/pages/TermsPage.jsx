import { FileText, Shield, Home } from 'lucide-react';

export default function TermsPage() {
  return (
    <div className="mx-auto w-full max-w-3xl px-2 sm:px-0 md:max-w-4xl lg:max-w-3xl">
      <div className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Пользовательское соглашение
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Версия 1.0
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-medium text-slate-500">
          <span className="h-2 w-2 rounded-full bg-emerald-500" />
          Документ актуален
        </div>
        <a
          href="/"
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-900"
        >
          <Home className="h-4 w-4" />
          На главную
        </a>
      </div>

      <div className="space-y-6">
        <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <FileText className="h-5 w-5 text-primary-600" />
            1. Принятие соглашения
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Используя сервис MoodNews, вы соглашаетесь с условиями данного
            Пользовательского соглашения. Если вы не согласны с условиями,
            пожалуйста, не используйте сервис.
          </p>

          <p className="mt-3 text-sm leading-relaxed text-slate-600">
            Регистрация на сервисе означает ваше полное и безоговорочное
            согласие с настоящим Пользовательским соглашением и Политикой
            обработки персональных данных.
          </p>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <Shield className="h-5 w-5 text-primary-600" />
            2. Условия использования
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Пользователь обязуется:
          </p>

          <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm text-slate-600">
            <li>
              Предоставить достоверную информацию при регистрации (email).
            </li>
            <li>
              Сохранять конфиденциальность пароля и учётных данных.
            </li>
            <li>
              Не использовать сервис в целях, нарушающих действующее
              законодательство.
            </li>
            <li>
              Принимать условия Политики конфиденциальности и Пользовательского
              соглашения.
            </li>
          </ol>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <Shield className="h-5 w-5 text-primary-600" />
            3. Интеллектуальная собственность
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Все права на контент, дизайн и код сервиса принадлежат их
            законным владельцам. Контент, агрегируемый сервисом, принадлежит
            соответствующим правообладателям (см. страницу «Правообладателям»).
          </p>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <Shield className="h-5 w-5 text-primary-600" />
            4. Отказ от гарантий
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Сервис является автоматизированным агрегатором и не осуществляет предварительную модерацию, редактирование или проверку достоверности материалов, полученных из открытых RSS-каналов СМИ. Администрация Сервиса не несет ответственности за содержание, актуальность, законность и достоверность информации, опубликованной третьими лицами (СМИ-первоисточниками), а также за возможные убытки, вызванные ознакомлением с такими материалами
          </p>
        </section>

        <section className="rounded-2xl border border-amber-200 bg-amber-50 p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <Shield className="h-5 w-5 text-amber-600" />
            5. Изменения соглашения
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Администрация вправе изменять настоящее соглашение. Обновлённые
            условия публикуются на данной странице. Продолжение использования
            сервиса после изменения условий означает принятие новых условий.
          </p>
        </section>

        <footer className="border-t border-slate-200 pt-6 text-center text-xs text-slate-400">
          <p>
            Пользовательское соглашение версии 1.0. Последнее обновление: 2026-09-19.
          </p>
          <a
            href="/"
            className="mt-3 inline-flex items-center gap-1.5 text-slate-500 hover:text-slate-700"
          >
            <Home className="h-3.5 w-3.5" />
            Вернуться на главную
          </a>
        </footer>
      </div>
    </div>
  );
}

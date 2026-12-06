import { ShieldCheck, Info, Home } from 'lucide-react';

export default function PrivacyPage() {
  return (
    <div className="mx-auto w-full max-w-3xl px-2 sm:px-0 md:max-w-4xl lg:max-w-3xl">
      <div className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Политика обработки персональных данных
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Политика конфиденциальности версии 1.0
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
            <ShieldCheck className="h-5 w-5 text-primary-600" />
            1. Какие данные собираются
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            При регистрации в сервисе собираются следующие персональные данные:
          </p>

          <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm text-slate-600">
            <li>
              <strong>Email</strong> — используется для аутентификации и идентификации аккаунта.
              Хранится в базе данных PostgreSQL. Не отображается публично.
            </li>
            <li>
              <strong>Пароль</strong> — хешируется с использованием bcrypt перед хранением.
              В открытом виде никогда не хранится и не передаётся.
            </li>
            <li>
              <strong>Имя пользователя (full_name)</strong> — отображается в интерфейсе.
              Поле необязательное.
            </li>
            <li>
              <strong>Аватар</strong> — изображение, загружаемое пользователем.
              Хранится в файловой системе сервера (backend/uploads/avatars/)
              и в виде URL в базе данных. Максимальный размер файла — 5 МБ.
              Допустимые форматы: JPG, PNG, WebP.<br /><br />

              <p>(Сервис не осуществляет сбор и обработку биометрических персональных данных. Загружаемый пользователем аватар используется исключительно для визуализации профиля внутри интерфейса; запрещено загружать реальные фотографии, позволяющие однозначно идентифицировать личность без согласия)</p>
            </li>
          </ol>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <Info className="h-5 w-5 text-primary-600" />
            2. Как используются данные
          </h2>

          <div className="space-y-3 text-sm text-slate-600">
            <p>
              <strong>Email и пароль</strong> — исключительно для аутентификации (JWT-токен).
            </p>
            <p>
              <strong>Имя</strong> — для отображения в интерфейсе (профиль, комментарии).
            </p>
            <p>
              <strong>Аватар</strong> — для отображения в профиле и заголовке приложения.
            </p>
            <p>
              <strong>Данные аналитики</strong> (статистика, тренды, топики) — агрегированные
              данные, не связанные с конкретным пользователем индивидуально.
            </p>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <Info className="h-5 w-5 text-primary-600" />
            3. Хранение данных
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Данные хранятся в базе данных PostgreSQL. Аватары хранятся в файловой системе
            сервера. Короткоживущий access-токен хранится только в памяти браузера,
            а refresh-токен — в защищённой HttpOnly-cookie. Сторонние cookies не используются.
          </p>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <ShieldCheck className="h-5 w-5 text-primary-600" />
            4. Передача данных третьим лицам
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Персональные данные пользователей не продаются и не передаются третьим лицам
            без явного согласия пользователя.
          </p>
          <p className="mt-3 text-sm leading-relaxed text-slate-600">
            Сервис использует Telegram-бот для отправки уведомлений. При подключении
            бота пользователь соглашается с тем, что информация о его взаимодействии
            с сервисом может быть передана в Telegram для доставки уведомлений.
          </p>
        </section>

        <section className="rounded-2xl border border-amber-200 bg-amber-50 p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <Info className="h-5 w-5 text-amber-600" />
            5. Cookies и локальное хранение
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Сервис использует <strong>localStorage</strong> браузера для хранения
            пользовательских настроек интерфейса (тема оформления). Refresh-токен
            аутентификации хранится в HttpOnly-cookie и недоступен JavaScript.
            Сторонние cookies и системы аналитики не используются.
          </p>
        </section>

        <section className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <ShieldCheck className="h-5 w-5 text-emerald-600" />
            6. Ваши права
          </h2>

          <div className="space-y-2 text-sm text-slate-600">
            <p>• Запросить копию ваших персональных данных (профиль).</p>
            <p>• Обновить имя, email или аватар.</p>
            <p>• Изменить пароль.</p>
            <p>• Отключить Telegram-уведомления.</p>
            <p>• Отозвать согласие с политикой конфиденциальности и пользовательским соглашением (см. раздел 7).</p>
          </div>
        </section>

        <section className="rounded-2xl border border-red-200 bg-red-50 p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <ShieldCheck className="h-5 w-5 text-red-600" />
            7. Отзыв согласия
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Вы можете отозвать ранее данное согласие в разделе{' '}
            <strong>«Настройки» → «Конфиденциальность и документы»</strong>.
          </p>
          <p className="mt-3 text-sm leading-relaxed text-slate-600">
            <strong>Предупреждение:</strong> отзыв согласия может повлиять на возможность
            использования отдельных функций сервиса. Без принятого пользовательского соглашения
            доступ к сервису ограничивается. Отзыв согласия на обработку персональных данных
            может привести к ограничению функциональности, связанной с вашим аккаунтом.
          </p>
        </section>

        <footer className="border-t border-slate-200 pt-6 text-center text-xs text-slate-400">
          <p>
            Политика конфиденциальности версии 1.0. Последнее обновление: 2026-09-19.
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

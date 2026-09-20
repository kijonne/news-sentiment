import { FileText, Newspaper, CheckCircle2, Home } from 'lucide-react'

export default function CopyrightPage() {
  return (
    <div className="mx-auto w-full max-w-3xl px-2 sm:px-0 md:max-w-4xl lg:max-w-3xl">
      <div className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Правообладателям
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Правовая информация и правила агрегации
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
            Правовая информация и правила агрегации
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Наш ресурс является автоматическим новостным агрегатором. Вся информация
            собирается роботом из открытых официальных источников (RSS-каналов СМИ)
            исключительно в ознакомительных целях.
          </p>

          <p className="mt-4 text-sm leading-relaxed text-slate-600">
            Мы строго соблюдаем законодательство РФ об авторском праве и интеллектуальной собственности:
          </p>

          <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm text-slate-600">
            <li>
              Мы публикуем только краткие аннотации (анонсы) материалов, не копируя текст статей целиком.
            </li>
            <li>
              Каждый новостной блок содержит обязательное упоминание первоисточника и прямую, открытую для индексации гиперссылку на оригинал статьи.
            </li>
            <li>
              Проект не извлекает коммерческую выгоду из перепечатки текстов и не присваивает себе авторство.
            </li>
          </ol>
        </section>

        <section className="rounded-2xl border border-amber-200 bg-amber-50 p-4 sm:p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <Newspaper className="h-5 w-5 text-amber-600" />
            Информация для правообладателей (СМИ)
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Если вы являетесь представителем средства массовой информации и:
          </p>

          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-600">
            <li>Обнаружили некорректное отображение вашего контента;</li>
            <li>Желаете изменить формат трансляции ваших материалов;</li>
            <li>Категорически против нахождения ваших анонсов на нашем ресурсе.</li>
          </ul>

          <p className="mt-4 text-sm leading-relaxed text-slate-600">
            Пожалуйста, напишите нам на электронную почту:{' '}
            <a
              href="mailto:support@mynewssite.ru"
              className="font-semibold text-emerald-700 hover:underline"
            >
              support@mynewssite.ru
            </a>.
          </p>
        </section>

        <section className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 sm:p-6 shadow-sm">
          <h2 className="mb-3 flex items-center gap-2 text-base sm:text-lg font-semibold text-slate-800">
            <CheckCircle2 className="h-5 w-5 text-emerald-600" />
            Гарантии
          </h2>

          <p className="text-sm leading-relaxed text-slate-600">
            Мы гарантируем рассмотрение вашего обращения в течение{' '}
            <strong>24 часов</strong> и, по вашему первому требованию, полностью заблокируем
            парсинг вашей ленты или удалим добавленные материалы.
          </p>
        </section>

<footer className="border-t border-slate-200 pt-6 text-center text-xs text-slate-400">
          <p>
            © 2026 MoodNews. Информационный сервис, функционирующий в режиме автоматического новостного агрегатора.
            Все права на материалы принадлежат их законным авторам и первоисточникам.
            Проект не осуществлял сбор персональных данных и не претендует на авторство чужих материалов. 18+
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
  )
}

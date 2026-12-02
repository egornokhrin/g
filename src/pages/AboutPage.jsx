import PageHeader from '../components/PageHeader';
import Stats from '../components/Stats';
import Features from '../components/Features';
import Team from '../components/Team';
import Testimonials from '../components/Testimonials';
import CtaBanner from '../components/CtaBanner';

// СТРАНИЦА «О НАС»
export default function AboutPage() {
  return (
    <>
      <PageHeader
        badge="История NORTH"
        title="О бренде"
        subtitle="Мы создаём подборки базовой одежды, в которой удобно жить, работать и отдыхать."
      />

      {/* Текстовый блок в две колонки: текст и картинка-заглушка */}
      <section className="section">
        <div className="container split">
          <div className="prose">
            <h2>Философия бренда</h2>
            <p>
              NORTH появился из идеи простого и функционального гардероба. Мы выбираем
              лаконичные силуэты, спокойные цвета и вещи, которые не теряют актуальности
              после одного сезона.
            </p>
            <p>
              Наша задача — сделать выбор одежды понятным: подробно описывать материалы
              и посадку, показывать сочетаемость вещей и помогать покупателям собирать
              комплекты без лишних усилий.
            </p>
          </div>
          <div className="ph ph--4x3">NORTH · минималистичный повседневный стиль</div>
        </div>
      </section>

      <Stats />
      <Features title="Наши принципы" subtitle="Что лежит в основе ассортимента и сервиса" />
      <Team />
      <Testimonials />
      <CtaBanner />
    </>
  );
}

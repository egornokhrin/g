import PageHeader from '../components/PageHeader';
import Calculator from '../components/Calculator';
import Faq from '../components/Faq';
import CtaBanner from '../components/CtaBanner';
import { calculator } from '../data/content';

// СТРАНИЦА «КАЛЬКУЛЯТОР»
export default function CalculatorPage() {
  return (
    <>
      <PageHeader
        badge="Персональная подборка"
        title="Подбор образа"
        subtitle="Отметьте категории одежды, чтобы увидеть пример структуры комплекта. Форма демонстрационная."
      />
      <Calculator />

      {/* Заглушка «результата расчёта». Значение меняется в content.js. */}
      <section className="section section--tight">
        <div className="container">
          <div className="result-card">
            <div>
              <div className="result-label">Ориентир стоимости комплекта</div>
              <p className="result-note">{calculator.resultNote}</p>
            </div>
            <div className="result-value">{calculator.resultValue}</div>
          </div>
        </div>
      </section>

      <Faq title="Вопросы о подборе" subtitle="Размеры, сочетания и состав комплекта" />
      <CtaBanner title="Нужна помощь с подбором?" text="Оставьте контакты — консультант поможет с выбором вещей." />
    </>
  );
}

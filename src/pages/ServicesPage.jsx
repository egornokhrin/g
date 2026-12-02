import PageHeader from '../components/PageHeader';
import ServicesGrid from '../components/ServicesGrid';
import Steps from '../components/Steps';
import Pricing from '../components/Pricing';
import Faq from '../components/Faq';
import CtaBanner from '../components/CtaBanner';

// СТРАНИЦА «УСЛУГИ»
export default function ServicesPage() {
  return (
    <>
      <PageHeader
        badge="Ассортимент магазина"
        title="Каталог одежды"
        subtitle="Базовые вещи, комфортный трикотаж, верхняя одежда и аксессуары для повседневного гардероба."
      />
      <ServicesGrid title="Категории каталога" subtitle="Выберите категорию и познакомьтесь с ассортиментом" />
      <Steps />
      <Pricing />
      <Faq />
      <CtaBanner title="Нужна помощь с выбором?" text="Напишите нам — поможем определиться с размером и сочетанием вещей." />
    </>
  );
}

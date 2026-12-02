import PageHeader from '../components/PageHeader';
import ProjectsGrid from '../components/ProjectsGrid';
import BeforeAfter from '../components/BeforeAfter';
import Stats from '../components/Stats';
import CtaBanner from '../components/CtaBanner';

// СТРАНИЦА «РАБОТЫ» (ПОРТФОЛИО)
export default function PortfolioPage() {
  return (
    <>
      <PageHeader
        badge="Подборки NORTH"
        title="Коллекции и образы"
        subtitle="Примеры сочетаний из базовых вещей и идеи для повседневного гардероба."
      />
      <ProjectsGrid title="Образы и подборки" subtitle="Идеи сочетаний для разных ситуаций" />
      <BeforeAfter />
      <Stats />
      <CtaBanner title="Соберите свой образ" text="Выберите вещи из каталога и дополните гардероб подходящими деталями." />
    </>
  );
}

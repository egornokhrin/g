// Глобальные настройки магазина одежды NORTH
export const site = {
  name: 'NORTH',
  tagline: 'одежда на каждый день',
  nav: [
    { key: 'home', label: 'Главная' },
    { key: 'services', label: 'Каталог' },
    { key: 'portfolio', label: 'Коллекции' },
    { key: 'about', label: 'О бренде' },
    { key: 'calculator', label: 'Подбор образа' },
    { key: 'contacts', label: 'Контакты' },
  ],
  headerCta: { label: 'Подобрать образ', page: 'calculator' },
  contacts: {
    phone: '+7 (495) 123-45-67',
    email: 'hello@north-fashion.example',
    address: 'Москва, ул. Тверская, 12 (демонстрационный адрес)',
    hours: 'Ежедневно, 10:00–21:00',
    telegram: '@north_fashion',
    telegramUrl: 'https://t.me/north_fashion',
  },
  footer: {
    about: 'NORTH — концептуальный магазин базовой одежды и вещей для повседневного гардероба.',
    columns: [
      { title: 'Магазин', links: [
        { label: 'Главная', page: 'home' },
        { label: 'Каталог', page: 'services' },
        { label: 'Коллекции', page: 'portfolio' },
        { label: 'О бренде', page: 'about' },
      ]},
      { title: 'Покупателям', links: [
        { label: 'Подбор образа', page: 'calculator' },
        { label: 'Контакты', page: 'contacts' },
        { label: 'Telegram', href: 'https://t.me/north_fashion' },
      ]},
    ],
    copyright: 'NORTH. Все права защищены.',
    author: 'Учебный проект интернет-магазина одежды',
  },
};

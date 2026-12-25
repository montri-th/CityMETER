/* The older page read data/old.json. */
const shops = fetch('data/shops.json');
const area = code => fetch(`data/areas/${code}.json`);
const logos = fetch('data/brand-logos.json');
const visitors = fetch('data/trend/visitors.json');
const html = '<section id="history-list"></section>';

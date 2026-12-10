// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the frontend icons.

// Small SVG icons used by the navigation and buttons. No application logic lives here.
const paths = {
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  people:
    "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M16 3a4 4 0 0 1 0 8 M22 21v-2a4 4 0 0 0-3-3.87 M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0",
  box: "m21 8-9 5-9-5 M12 13v9 M3 7l9-5 9 5v10l-9 5-9-5z M7.5 4.5l9 5",
  flask:
    "M9 3h6 M10 3v6l-6 10a1.5 1.5 0 0 0 1.3 2h13.4a1.5 1.5 0 0 0 1.3-2L14 9V3 M8 14h8",
  shield: "M12 22s9-4 9-11V4l-9-3-9 3v7c0 7 9 11 9 11 M9 11l2 2 4-4",
  plus: "M12 5v14 M5 12h14",
  arrow: "M5 12h14 M13 6l6 6-6 6",
  search: "M21 21l-4.3-4.3 M19 10.5a8.5 8.5 0 1 1-17 0 8.5 8.5 0 0 1 17 0",
  refresh:
    "M20 7v5h-5 M4 17v-5h5 M5.5 7a8 8 0 0 1 13-2L20 7 M4 17l1.5 2a8 8 0 0 0 13-2",
  logout: "M9 21H4V3h5 M13 8l5 4-5 4 M7 12h11",
  close: "M6 6l12 12 M18 6 6 18",
  activity: "M3 12h4l3-8 4 16 3-8h4",
  calendar: "M8 2v4 M16 2v4 M3 10h18 M3 4h18v17H3z",
  lock: "M5 11h14v10H5z M8 11V7a4 4 0 0 1 8 0v4",
  edit: "m16 3 5 5-13 13H3v-5z M13 6l5 5",
  check: "M5 12l4 4L19 6",
  mail: "M3 5h18v14H3z M3 5l9 7 9-7",
  heart:
    "M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8",
};
const getIcon = (name) =>
  `<svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.55"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path d="${paths[name] || paths.grid}" />
  </svg>`;

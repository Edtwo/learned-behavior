// config.js: switches.
// Playtest mode (consent screen, end-of-run survey, sending anonymous run data) is ON when the game is hosted
// (any address that is not this computer) and OFF on localhost. Override with ?playtest=1 or ?playtest=0.
const LOCAL = typeof location !== "undefined" && ["localhost", "127.0.0.1", "[::1]", ""].includes(location.hostname);
export const PLAYTEST_ENABLED = !LOCAL;

// Where finished runs are sent (Vercel functions in api/; the local dev server imitates them).
export const SUBMIT_URL = "/api/submit";
export const DELETE_URL = "/api/delete";

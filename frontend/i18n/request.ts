import { getRequestConfig } from "next-intl/server";

import messages from "../messages/es-PE.json";

export const DEFAULT_LOCALE = "es-PE";

export default getRequestConfig(async () => ({
  locale: DEFAULT_LOCALE,
  messages,
}));

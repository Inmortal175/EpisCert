import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { NextIntlClientProvider } from "next-intl";
import { getLocale, getMessages } from "next-intl/server";

import { AuthProvider } from "@/lib/auth";
import { getPublicThemeSettings } from "@/lib/api/resources/theme";
import { getForegroundColor } from "@/lib/theme/contrast";

import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Certificados",
  description: "Sistema de Generación de Certificados",
};

export default async function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const locale = await getLocale();
  const messages = await getMessages();

  // Fetchear tema dinámico con timeout y fallback.
  // Default: azul profesional (#2563eb) + foreground blanco.
  let primaryColor = "#2563eb";
  let primaryForeground = "#ffffff";

  try {
    // Fetchear con timeout de 300ms (si tarda más, usa default)
    const timeoutPromise = new Promise<never>((_, reject) =>
      setTimeout(() => reject(new Error("Timeout")), 300)
    );

    const themeSettings = await Promise.race([
      getPublicThemeSettings(),
      timeoutPromise,
    ]);

    primaryColor = themeSettings.primary_color;
    primaryForeground = getForegroundColor(primaryColor);
  } catch (_err) {
    // Fallback silencioso al default si falla el fetch o timeout.
    // No logueamos el error porque es esperado en ciertos entornos
    // (offline, red lenta, backend caído durante build).
  }

  return (
    <html lang={locale} className={inter.variable}>
      <head>
        <style>
          {`:root {
            --primary: ${primaryColor};
            --primary-foreground: ${primaryForeground};
          }`}
        </style>
      </head>
      <body className="antialiased">
        <NextIntlClientProvider locale={locale} messages={messages}>
          <AuthProvider>{children}</AuthProvider>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}

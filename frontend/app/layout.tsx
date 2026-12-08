import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { headers } from "next/headers";
import { NextIntlClientProvider } from "next-intl";
import { getLocale, getMessages } from "next-intl/server";

import { ThemeSettingsReadSchema } from "@/lib/api/resources/theme";
import { AuthProvider } from "@/lib/auth";
import { DEFAULT_ENTITY_NAME } from "@/lib/public/institution";
import { fetchPublicFromServer } from "@/lib/public/server-api";
import { getForegroundColor } from "@/lib/theme/contrast";

import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

async function publicHost(): Promise<string | null> {
  const requestHeaders = await headers();
  return (
    requestHeaders.get("x-forwarded-host") ?? requestHeaders.get("host")
  );
}

export async function generateMetadata(): Promise<Metadata> {
  const data = (await fetchPublicFromServer(
    "/public/institution-settings",
    await publicHost(),
  )) as { entity_name?: string } | null;

  return {
    title: data?.entity_name || DEFAULT_ENTITY_NAME,
    description: "Sistema de Generación de Certificados",
  };
}

export default async function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const locale = await getLocale();
  const messages = await getMessages();

  // Tema dinámico. Default: azul profesional (#2563eb) + foreground blanco.
  let primaryColor = "#2563eb";
  let primaryForeground = "#ffffff";

  const theme = ThemeSettingsReadSchema.safeParse(
    await fetchPublicFromServer("/public/theme-settings", await publicHost()),
  );
  if (theme.success) {
    primaryColor = theme.data.primary_color;
    primaryForeground = getForegroundColor(primaryColor);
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

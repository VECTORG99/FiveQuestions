/**
 * URL base de la API real. Llega por NEXT_PUBLIC_API_URL, que Next.js incorpora al compilar.
 * Sin ella la web no tiene a quién preguntarle: falla con un mensaje claro en vez de inventar una URL.
 */
export function urlApi(valor: string | undefined = process.env.NEXT_PUBLIC_API_URL): string {
  const url = valor?.trim();
  if (!url) {
    throw new Error("Falta NEXT_PUBLIC_API_URL: define la URL de la API (ver .env.example).");
  }
  if (!/^https?:\/\//.test(url)) {
    throw new Error(`NEXT_PUBLIC_API_URL debe empezar con http:// o https://, y vale «${url}».`);
  }
  return url.replace(/\/+$/, "");
}

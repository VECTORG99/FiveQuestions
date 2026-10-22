/**
 * URL base de la API real. Llega por NEXT_PUBLIC_API_URL, que Next.js incorpora al compilar.
 * Sin ella la web no tiene a quién preguntarle: falla con un mensaje claro en vez de inventar una URL.
 */
export function urlApi(valor: string | undefined = process.env.NEXT_PUBLIC_API_URL): string {
  const texto = valor?.trim();
  if (!texto) {
    throw new Error("Falta NEXT_PUBLIC_API_URL: define la URL de la API (ver .env.example en la raíz del repositorio).");
  }
  let url: URL;
  try {
    url = new URL(texto);
  } catch {
    throw new Error(`NEXT_PUBLIC_API_URL no es una URL válida: «${texto}».`);
  }
  if ((url.protocol !== "http:" && url.protocol !== "https:") || !url.hostname) {
    throw new Error(`NEXT_PUBLIC_API_URL debe empezar con http:// o https:// e incluir el servidor, y vale «${texto}».`);
  }
  return texto.replace(/\/+$/, "");
}

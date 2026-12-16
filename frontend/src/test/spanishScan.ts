/**
 * Detector for Spanish UI text (T-FE-03). Lives in src/test/, which the scan
 * itself skips because this file must contain the Spanish word list.
 */
export const SPANISH_WORDS = [
  "Buscar",
  "Búsqueda",
  "Descargar",
  "Biblioteca",
  "Configuración",
  "Pendientes",
  "Inicio",
  "Guardar",
  "Guardado",
  "Cargando",
  "Explorar",
  "Lectura",
  "Apuntes",
  "Ajustes",
  "Cancelar",
  "Aceptar",
  "Volver",
  "Siguiente",
  "Anterior",
  "Cerrar",
  "Abrir",
  "Reintentar",
  "Error de conexión",
  "sin conexión",
  "en línea",
  "Bienvenido",
  "Eliminar",
  "Compartir",
  "Verificar",
];

const ACCENTED = /[áéíóúñÁÉÍÓÚÑ¿¡]/;

/** Extracts string literals and JSX text nodes from TS/TSX source. */
export function extractUiStrings(source: string): string[] {
  const out: string[] = [];
  const literal = /(["'`])((?:\\.|(?!\1)[^\\\n])*)\1/g;
  for (const m of source.matchAll(literal)) out.push(m[2]);
  const jsxText = />([^<>{}=;]*[A-Za-zÀ-ÿ][^<>{}=;]*)</g;
  for (const m of source.matchAll(jsxText)) out.push(m[1]);
  return out;
}

export function findSpanish(text: string): string[] {
  const hits: string[] = [];
  const lower = text.toLowerCase();
  for (const w of SPANISH_WORDS) {
    const needle = w.toLowerCase();
    const re = new RegExp(`(^|[^\\p{L}])${needle.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}($|[^\\p{L}])`, "u");
    if (re.test(lower)) hits.push(w);
  }
  if (ACCENTED.test(text)) hits.push("accented Spanish character");
  return hits;
}

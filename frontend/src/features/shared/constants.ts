import { SEARCH_LANGUAGES, SEARCH_SOURCES, type TopicId } from "../../api";
import type { TopicFilters } from "../../offline";

/** Default storage budget of a study pack: 250 KB (docs/13 planner meter). */
export const DEFAULT_BUDGET_BYTES = 250_000;
export const DEFAULT_STUDY_MINUTES = 30;

/** Closed-domain filters for a topic search: every language and source, 20 results. */
export function defaultFilters(): TopicFilters {
  return { languages: [...SEARCH_LANGUAGES], sources: [...SEARCH_SOURCES], max_results: 20 };
}

export function isTopicId(value: string | undefined, ids: readonly string[]): value is TopicId {
  return value !== undefined && ids.includes(value);
}

/**
 * Curated Peru guided-route catalog (data/feature_store/peru_guided_catalog.json). The client
 * has no endpoint that lists it, so Start/Goal choices are these fixed ids and titles.
 */
export const PERU_CATALOG: ReadonlyArray<{ id: string; title: string; bytes: number }> = [
  { id: "Peru", title: "Peru", bytes: 4699 },
  { id: "Lake_Titicaca", title: "Lake Titicaca", bytes: 4439 },
  { id: "Machu_Picchu", title: "Machu Picchu", bytes: 4316 },
  { id: "South_America", title: "South America", bytes: 4714 },
  { id: "Bolivia", title: "Bolivia", bytes: 4503 },
  { id: "Inca_Empire", title: "Inca Empire", bytes: 4637 },
  { id: "Andes", title: "Andes", bytes: 4194 },
  { id: "Lima", title: "Lima", bytes: 4660 },
  { id: "Chile", title: "Chile", bytes: 4709 },
  { id: "Brazil", title: "Brazil", bytes: 4649 },
  { id: "Argentina", title: "Argentina", bytes: 4683 },
  { id: "Ecuador", title: "Ecuador", bytes: 4741 },
  { id: "Pacific_Ocean", title: "Pacific Ocean", bytes: 4705 },
  { id: "Agriculture", title: "Agriculture", bytes: 3839 },
  { id: "Biodiversity", title: "Biodiversity", bytes: 4609 },
];

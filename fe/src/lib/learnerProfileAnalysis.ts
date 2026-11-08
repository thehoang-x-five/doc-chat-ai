import type { PersonalLearnerProfile } from './api';

type Concept = PersonalLearnerProfile['concepts'][number];
export type ConceptAssessment = 'needsEvidence' | 'reviewTopic' | 'positiveEvidence';

export function conceptAssessment(concept: Concept): ConceptAssessment {
  return concept.confidence < .4 || concept.attempts < 2 || !concept.source_ids.length ? 'needsEvidence' : concept.mastery < .7 ? 'reviewTopic' : 'positiveEvidence';
}

export function learnerProfileAnalysis(profile: PersonalLearnerProfile) {
  const observed = profile.concepts.filter(concept => Number.isInteger(concept.attempts) && concept.attempts > 0
    && Number.isFinite(concept.confidence) && concept.confidence >= 0 && concept.confidence <= 1
    && Number.isFinite(concept.mastery) && concept.mastery >= 0 && concept.mastery <= 1);
  return {
    observedCount: observed.length,
    needsEvidence: observed.filter(concept => conceptAssessment(concept) === 'needsEvidence'),
    reviewTopic: observed.filter(concept => conceptAssessment(concept) === 'reviewTopic'),
    positiveEvidence: observed.filter(concept => conceptAssessment(concept) === 'positiveEvidence'),
  };
}

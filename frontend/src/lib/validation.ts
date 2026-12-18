import type { Opportunity, OpportunityType } from '@/types/opportunity';
import { TYPE_OPTIONS } from '@/lib/constants';

export interface ValidationError {
  field: string;
  message: string;
}

function isValidUrl(str: string): boolean {
  try {
    const u = new URL(str);
    return u.protocol === 'http:' || u.protocol === 'https:';
  } catch {
    return false;
  }
}

export function validateOpportunity(
  opp: Partial<Opportunity>,
  isEdit: boolean
): ValidationError[] {
  const errors: ValidationError[] = [];

  if (!opp.title?.trim()) {
    errors.push({ field: 'title', message: 'Title is required' });
  }
  if (!opp.type || !TYPE_OPTIONS.includes(opp.type as OpportunityType)) {
    errors.push({ field: 'type', message: 'Choose a supported opportunity type' });
  }
  // Empty deadline is the contract's explicit rolling/evergreen value.
  if (typeof opp.deadline !== 'string') {
    errors.push({ field: 'deadline', message: 'Deadline must be a date or an empty rolling value' });
  } else if (opp.deadline !== '') {
    const date = new Date(`${opp.deadline}T00:00:00Z`);
    if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(opp.deadline) || Number.isNaN(date.getTime()) || date.toISOString().slice(0, 10) !== opp.deadline) {
      errors.push({ field: 'deadline', message: 'Use a valid YYYY-MM-DD date or leave it empty for rolling opportunities' });
    }
  }
  if (opp.link && !isValidUrl(opp.link)) {
    errors.push({ field: 'link', message: 'Enter a valid URL' });
  }
  if (isEdit && !opp.id) {
    errors.push({ field: 'id', message: 'Missing opportunity ID for edit' });
  }

  return errors;
}

export function getFieldError(
  errors: ValidationError[],
  field: string
): string | undefined {
  return errors.find(e => e.field === field)?.message;
}

import { ChevronDown } from 'lucide-react';
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';

export interface AgentMultiSelectOption {
  id: string;
  label: string;
  description?: string;
}

export function AgentMultiSelect({ label, options, value, onChange, disabled = false, max, emptyLabel }: {
  label: string;
  options: AgentMultiSelectOption[];
  value: string[];
  onChange: (value: string[]) => void;
  disabled?: boolean;
  max?: number;
  emptyLabel: string;
}) {
  const selected = new Set(value);
  const first = options.find(option => selected.has(option.id));
  const summary = value.length === 0
    ? emptyLabel
    : value.length === 1
      ? first?.label || value[0]
      : `${first?.label || value[0]} +${value.length - 1}`;

  return <div className="min-w-0 space-y-1" data-agent-multi-select>
    <span className="text-xs">{label}</span>
    <DropdownMenu modal={false}>
      <DropdownMenuTrigger asChild>
        <button type="button" aria-label={label} disabled={disabled} className="flex h-9 w-full min-w-0 items-center gap-2 rounded-md border border-input bg-background px-3 text-left text-xs outline-none hover:bg-muted/40 focus-visible:ring-1 focus-visible:ring-primary/30 disabled:opacity-50">
          <span className={`min-w-0 flex-1 truncate ${value.length ? 'text-foreground' : 'text-muted-foreground'}`} title={summary}>{summary}</span>
          {value.length > 0 && <span className="shrink-0 text-[11px] tabular-nums text-muted-foreground">{value.length}</span>}
          <ChevronDown size={14} className="shrink-0 text-muted-foreground" />
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" className="max-h-72 w-[min(340px,calc(100vw-24px))] overflow-y-auto">
        <DropdownMenuLabel className="text-xs font-normal text-muted-foreground">{label}{max ? ` · ${value.length}/${max}` : ''}</DropdownMenuLabel>
        {options.map(option => {
          const checked = selected.has(option.id);
          return <DropdownMenuCheckboxItem key={option.id} data-agent-choice={option.id} checked={checked}
            disabled={!checked && max !== undefined && value.length >= max}
            onCheckedChange={next => onChange(next ? [...value, option.id] : value.filter(id => id !== option.id))}
            onSelect={event => event.preventDefault()} className="items-start">
            <span className="min-w-0"><span className="block break-words text-xs">{option.label}</span>{option.description && <span className="mt-0.5 block break-words text-[11px] text-muted-foreground">{option.description}</span>}</span>
          </DropdownMenuCheckboxItem>;
        })}
        {!options.length && <p className="px-2 py-3 text-xs text-muted-foreground">{emptyLabel}</p>}
      </DropdownMenuContent>
    </DropdownMenu>
  </div>;
}

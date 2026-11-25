import type { ReactNode } from 'react';
import * as SheetPrimitive from '@radix-ui/react-dialog';
import { Sheet, SheetTitle } from '@/components/ui/sheet';

export function ChatSidePanel({ mobile, open, onOpenChange, title, side = 'right', children }: {
  mobile: boolean;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  side?: 'left' | 'right';
  children: ReactNode;
}) {
  // One content tree preserves drafts and filters when the viewport changes.
  return <Sheet modal={false} open={open} onOpenChange={onOpenChange}>
    <SheetPrimitive.Content aria-describedby={undefined} data-chat-details
      onEscapeKeyDown={event => { if (document.querySelector('[data-note-insert-menu]')) event.preventDefault(); }}
      onInteractOutside={event => event.preventDefault()}
      onOpenAutoFocus={event => { if (!mobile) event.preventDefault(); }}
      className={`${mobile ? `chat-details-sheet fixed inset-y-0 ${side === 'left' ? 'left-0' : 'right-0'} z-50 flex flex-col gap-0 p-0` : 'chat-details-dock'} chat-details-enter outline-none`}>
      <SheetTitle className="sr-only">{title}</SheetTitle>
      <div className="chat-details-body">{children}</div>
    </SheetPrimitive.Content>
  </Sheet>;
}

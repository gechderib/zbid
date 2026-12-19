import { User as UserIcon } from "lucide-react";
import { Link } from "react-router-dom";

import { Logo } from "@/components/Logo";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/ui/Button";
import { ChipGroup, type ChipOption } from "@/components/ui/ChipGroup";
import { NotificationBell } from "@/features/notifications/components/NotificationBell";
import { useAuthSheet } from "@/stores/authSheetStore";
import { useAuthStore } from "@/stores/authStore";

/**
 * The header shared by the feed screens (Home, Draws): logo, account actions and one
 * row of filter chips.
 */
export function FeedHeader({
  filters,
  filter,
  onFilter,
  filterLabel,
}: {
  filters: readonly ChipOption[];
  filter: string;
  onFilter: (key: string) => void;
  filterLabel: string;
}) {
  const user = useAuthStore((s) => s.user);
  const openAuthSheet = useAuthSheet((s) => s.open);

  return (
    <PageHeader
      title={
        <>
          <span className="sr-only">zbid</span>
          <span aria-hidden="true">
            <Logo size="lg" />
          </span>
        </>
      }
      action={
        <div className="-mr-2 flex items-center">
          {user ? (
            <>
              <NotificationBell />
              <Link
                to="/me"
                aria-label="Profile"
                className="flex size-10 items-center justify-center rounded-full text-fg transition-colors hover:bg-selected"
              >
                <UserIcon className="size-[22px]" />
              </Link>
            </>
          ) : (
            <Button
              size="sm"
              className="ml-1 w-auto"
              onClick={() => openAuthSheet("login")}
            >
              Log in
            </Button>
          )}
        </div>
      }
    >
      <ChipGroup
        label={filterLabel}
        options={filters}
        value={filter}
        onChange={onFilter}
      />
    </PageHeader>
  );
}

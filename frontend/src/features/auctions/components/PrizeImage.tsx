import { Gift } from "lucide-react";

import { ProductImage } from "@/components/ui/ProductImage";
import { cn } from "@/lib/cn";

/** The prize photo, or a quiet placeholder tile when the draw has none yet. Same box either
 * way, so cards never change height. Size it with `className` (e.g. `aspect-photo w-full`). */
export function PrizeImage({
  src,
  alt,
  className,
}: {
  src?: string | null;
  alt: string;
  className?: string;
}) {
  if (src) return <ProductImage src={src} alt={alt} className={className} />;
  return (
    <div
      role="img"
      aria-label={alt}
      className={cn(
        "relative flex items-center justify-center overflow-hidden bg-photo",
        className,
      )}
    >
      <span className="flex size-1/4 min-h-10 min-w-10 max-h-20 max-w-20 items-center justify-center rounded-full bg-card/80 text-primary shadow-card">
        <Gift className="size-1/2" strokeWidth={1.5} aria-hidden="true" />
      </span>
    </div>
  );
}

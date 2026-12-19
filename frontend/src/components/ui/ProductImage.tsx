import { useEffect, useRef, useState } from "react";

import { cn } from "@/lib/cn";

/**
 * Product photo that never shifts layout and never pops in. The box keeps its size from
 * `className` (e.g. `aspect-photo w-full`), shows the `photo` placeholder tint, then fades the
 * image in over 240 ms once it has decoded. `focal` sets which part survives the crop.
 */
export function ProductImage({
  src,
  alt,
  focal = "50% 50%",
  className,
}: {
  src: string;
  alt: string;
  focal?: string;
  className?: string;
}) {
  const ref = useRef<HTMLImageElement>(null);
  const [loaded, setLoaded] = useState(false);

  // An image served from cache can finish before React attaches onLoad.
  useEffect(() => {
    setLoaded(Boolean(ref.current?.complete && ref.current.naturalWidth));
  }, [src]);

  return (
    <div className={cn("relative overflow-hidden bg-photo", className)}>
      <img
        ref={ref}
        src={src}
        alt={alt}
        loading="lazy"
        decoding="async"
        onLoad={() => setLoaded(true)}
        style={{ objectPosition: focal }}
        className={cn(
          "absolute inset-0 size-full object-cover transition-opacity duration-[240ms] ease-out motion-reduce:transition-none",
          loaded ? "opacity-100" : "opacity-0",
        )}
      />
    </div>
  );
}

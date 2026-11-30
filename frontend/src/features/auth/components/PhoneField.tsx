import type { UseFormRegisterReturn } from "react-hook-form";

import { FieldError, Input, Label } from "@/components/ui/Input";

import { filterPhoneInput } from "../phone";

/** The "+251 [9-digit number]" phone field shared by login and register — the fixed country
 * code prefix is never part of the submitted/typed value, only shown beside it. */
export function PhoneField({
  register,
  error,
}: {
  register: UseFormRegisterReturn;
  error?: string;
}) {
  return (
    <div>
      <Label htmlFor="phone">Phone number</Label>
      <div className="flex items-stretch gap-2">
        <span className="flex shrink-0 items-center rounded-xl border border-cream-400 bg-cream-200 px-3 text-sm font-semibold text-ink-700">
          +251
        </span>
        <Input
          id="phone"
          type="tel"
          inputMode="numeric"
          autoComplete="tel-national"
          placeholder="911234567"
          className="flex-1"
          {...register}
          onChange={(e) => {
            e.target.value = filterPhoneInput(e.target.value);
            register.onChange(e);
          }}
        />
      </div>
      <FieldError>{error}</FieldError>
    </div>
  );
}

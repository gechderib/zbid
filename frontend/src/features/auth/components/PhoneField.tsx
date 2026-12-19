import type { UseFormRegisterReturn } from "react-hook-form";

import { FieldError, Label, TabInput } from "@/components/ui/Input";

import { filterPhoneInput } from "../phone";

/** The "+251 [9-digit number]" phone field shared by login and register — the fixed country
 * code prefix is never part of the submitted/typed value, only shown beside it. */
export function PhoneField({
  register,
  error,
  invalid = false,
}: {
  register: UseFormRegisterReturn;
  error?: string;
  /** Red outline without a message, for a server error that belongs to the whole form. */
  invalid?: boolean;
}) {
  return (
    <div>
      <Label htmlFor="phone">Phone number</Label>
      <TabInput
        tab="+251"
        id="phone"
        type="tel"
        inputMode="numeric"
        autoComplete="tel-national"
        placeholder="911234567"
        invalid={Boolean(error) || invalid}
        {...register}
        onChange={(e) => {
          e.target.value = filterPhoneInput(e.target.value);
          register.onChange(e);
        }}
      />
      <FieldError>{error}</FieldError>
    </div>
  );
}

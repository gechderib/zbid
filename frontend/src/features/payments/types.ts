export interface Payment {
  id: string;
  internal_reference: string;
  purpose: string;
  purpose_ref_id: string | null;
  amount: string;
  currency: string;
  status: string;
  checkout_url: string | null;
  payment_method: string | null;
  direct_charge_auth_type: string | null;
  initiated_at: string;
  completed_at: string | null;
  expires_at: string;
}

export interface PaymentMethod {
  slug: string;
  name: string;
}

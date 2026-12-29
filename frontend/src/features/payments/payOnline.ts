/** Paying an invoice online. */
import { api } from "@/api";

declare global { interface Window { Razorpay?: new (o: object) => { open: () => void } } }

export async function payOnline(invoiceId: number) {
  const order = await api.post(`/invoices/${invoiceId}/checkout`);
  if (!window.Razorpay) await new Promise<void>((ok, no) => {
    document.head.append(Object.assign(document.createElement("script"), { src: "https://checkout.razorpay.com/v1/checkout.js", onload: () => ok(), onerror: () => no(new Error("The payment page couldn't load.")) }));
  });
  return new Promise((ok, no) => new window.Razorpay!({
    key: order.key, amount: order.amount, currency: order.currency, name: order.name, description: order.description, order_id: order.order_id,
    handler: (r: Record<string, string>) => api.post(`/payments/${order.payment_id}/confirm`, { razorpay_payment_id: r.razorpay_payment_id, razorpay_signature: r.razorpay_signature }).then(ok, no),
    modal: { ondismiss: () => no(new Error("Payment not completed. If money left your account, use Check payment under Payments.")) },
  }).open());
}

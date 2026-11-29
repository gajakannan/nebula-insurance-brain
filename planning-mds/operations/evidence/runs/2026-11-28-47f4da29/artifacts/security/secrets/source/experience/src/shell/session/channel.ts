/** Same-origin cross-tab signals (ADR-0082 D8). BroadcastChannel is same-origin by
 * construction and survives an opener cut by the identity provider's opener policy. */
export const CHANNEL_NAME = "nebula-session";

export type ChannelMessage =
  | { type: "signed-out" }
  | { type: "principal-changed" }
  | { type: "nebula.reauth"; ref: string };

let channel: BroadcastChannel | null = null;

function open(): BroadcastChannel | null {
  if (typeof BroadcastChannel === "undefined") return null;
  channel ??= new BroadcastChannel(CHANNEL_NAME);
  return channel;
}

export function postMessageToTabs(message: ChannelMessage): void {
  open()?.postMessage(message);
}

export function listen(handler: (message: ChannelMessage) => void): () => void {
  const source = open();
  if (!source) return () => undefined;
  const listener = (event: MessageEvent) => {
    const data = event.data as Partial<ChannelMessage> | null;
    if (data && typeof data.type === "string") handler(data as ChannelMessage);
  };
  source.addEventListener("message", listener);
  return () => source.removeEventListener("message", listener);
}

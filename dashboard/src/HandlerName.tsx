import { handlerList } from "./api";
import { useApi } from "./useApi";

export function HandlerName({ handlerId }: Readonly<{ handlerId: string }>) {
  const { data } = useApi("/handlers", handlerList);
  const handler = data?.find((one) => one.handler_id === handlerId);
  return handler?.name ?? handlerId;
}

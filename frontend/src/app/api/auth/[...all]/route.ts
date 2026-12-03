import { toNextJsHandler } from "better-auth/next-js";

import { auth } from "@/lib/auth";

const handlers = toNextJsHandler(auth);

export const GET = handlers.GET;

export async function POST(request: Request) {
  const path = new URL(request.url).pathname;
  if (path.includes("/sign-up")) {
    return Response.json(
      { error: { message: "Pendaftaran hanya lewat /register." } },
      { status: 403 },
    );
  }
  return handlers.POST(request);
}

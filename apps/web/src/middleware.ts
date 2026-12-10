import { NextResponse, type NextRequest } from "next/server";

// Sans cookie de session, toute page (sauf /login) redirige vers /login.
// La validité réelle du jeton est vérifiée par l'API à chaque appel.
export function middleware(request: NextRequest) {
  const hasSession = request.cookies.has("access_token");
  const isLogin = request.nextUrl.pathname === "/login";

  if (!hasSession && !isLogin) {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  return NextResponse.next();
}

export const config = {
  // Exclut les appels /api (proxy vers FastAPI) et les fichiers statiques.
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"],
};

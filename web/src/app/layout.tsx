import "@fontsource-variable/inter";
import "@fontsource-variable/manrope";
import "maplibre-gl/dist/maplibre-gl.css";
import "./globals.css";
export const metadata = {
  title: "Raahat • Delhi night rescue",
  description: "Explore a simulated night of winter rescue dispatch in Delhi.",
};
export default function Root({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

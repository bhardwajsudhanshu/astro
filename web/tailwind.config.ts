import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#0B0D17",
        indigoDeep: "#131629",
        cardSurface: "#181C34",
        gold: "#D4AF37",
        goldSoft: "#F3D98B",
        starlight: "#F4F6FB",
        mutedSlate: "#9EA5C4",
        cosmicPurple: "#7B61FF",
        nebulaTeal: "#2DD4BF",
      },
    },
  },
  plugins: [],
};

export default config;

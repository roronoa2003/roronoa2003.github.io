import {defineConfig} from 'vite';
export default defineConfig({base:'./',build:{target:'es2022',assetsInlineLimit:0,chunkSizeWarningLimit:9999,modulePreload:false,cssCodeSplit:false,rollupOptions:{output:{inlineDynamicImports:true,entryFileNames:'game.js',assetFileNames:'game[extname]'}}},esbuild:{legalComments:'none'}} as any);

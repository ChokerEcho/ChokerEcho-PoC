#!/usr/bin/env node

/**
 * Setup script for ONNX Runtime Web
 * Copies WASM files from node_modules to public directory
 */

const fs = require('fs');
const path = require('path');

const SOURCE_DIR = path.join(__dirname, '../node_modules/onnxruntime-web/dist');
const TARGET_DIR = path.join(__dirname, '../public');

const FILES_TO_COPY = [
  // WASM files
  'ort-wasm-simd-threaded.wasm',
  'ort-wasm-simd-threaded.jsep.wasm',
  'ort-wasm-simd-threaded.jspi.wasm',
  'ort-wasm-simd-threaded.asyncify.wasm',
  // JavaScript module files
  'ort-wasm-simd-threaded.mjs',
  'ort-wasm-simd-threaded.jsep.mjs',
  'ort-wasm-simd-threaded.jspi.mjs',
  'ort-wasm-simd-threaded.asyncify.mjs',
];

console.log('🚀 Setting up ONNX Runtime Web WASM files...\n');

// Check if source directory exists
if (!fs.existsSync(SOURCE_DIR)) {
  console.error('❌ Error: onnxruntime-web not found in node_modules');
  console.error('   Please run: bun install (or npm install)');
  process.exit(1);
}

// Create target directory if it doesn't exist
if (!fs.existsSync(TARGET_DIR)) {
  fs.mkdirSync(TARGET_DIR, { recursive: true });
  console.log('✅ Created public directory');
}

let copiedCount = 0;
let skippedCount = 0;

// Copy each WASM file
FILES_TO_COPY.forEach((filename) => {
  const sourcePath = path.join(SOURCE_DIR, filename);
  const targetPath = path.join(TARGET_DIR, filename);

  if (!fs.existsSync(sourcePath)) {
    console.log(`⚠️  Skipping ${filename} (not found in source)`);
    skippedCount++;
    return;
  }

  try {
    fs.copyFileSync(sourcePath, targetPath);
    const stats = fs.statSync(targetPath);
    const sizeKB = (stats.size / 1024).toFixed(2);
    console.log(`✅ Copied ${filename} (${sizeKB} KB)`);
    copiedCount++;
  } catch (error) {
    console.error(`❌ Failed to copy ${filename}:`, error.message);
  }
});

console.log('\n📊 Summary:');
console.log(`   Copied: ${copiedCount} files`);
console.log(`   Skipped: ${skippedCount} files`);
console.log(`   Target: ${TARGET_DIR}`);

if (copiedCount > 0) {
  console.log('\n✨ ONNX Runtime Web setup complete!');
  console.log('   You can now use real-time recognition at /realtime');
} else {
  console.log('\n⚠️  Warning: No files were copied');
  console.log('   Please check your onnxruntime-web installation');
  process.exit(1);
}

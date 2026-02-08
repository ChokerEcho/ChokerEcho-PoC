import { NextRequest, NextResponse } from 'next/server';
import { writeFile, mkdir } from 'fs/promises';
import path from 'path';
import { recordUpload } from '@/lib/store';

export async function POST(request: NextRequest) {
  try {
    const formData = await request.formData();
    const file = formData.get('file') as File | null;
    const label = (formData.get('label') as string) || 'a';

    if (!file) {
      return NextResponse.json(
        { status: 'error', message: 'No file provided' },
        { status: 400 }
      );
    }

    // アップロードディレクトリを作成
    const uploadDir = path.join(process.cwd(), 'uploads', label);
    await mkdir(uploadDir, { recursive: true });

    // ファイルを保存
    const timestamp = Math.floor(Date.now() / 1000);
    const filename = `${label}_${timestamp}.wav`;
    const filepath = path.join(uploadDir, filename);

    const bytes = await file.arrayBuffer();
    const buffer = Buffer.from(bytes);
    await writeFile(filepath, buffer);

    // ステータス更新
    recordUpload(label);

    return NextResponse.json({ status: 'ok', filename });
  } catch (error) {
    console.error('Upload error:', error);
    return NextResponse.json(
      { status: 'error', message: 'Upload failed' },
      { status: 500 }
    );
  }
}

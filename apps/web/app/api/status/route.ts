import { NextResponse } from 'next/server';
import { getState } from '@/lib/store';

export const dynamic = 'force-dynamic';

export async function GET() {
  const state = getState();

  return NextResponse.json({
    lastUploadTime: state.lastUploadTime,
    lastFilename: state.lastFilename,
    totalCount: state.totalCount,
    currentLabel: state.currentLabel,
  });
}

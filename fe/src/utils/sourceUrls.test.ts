import assert from 'node:assert/strict';
import { test } from 'node:test';
import { isYoutubeUrl } from './sourceUrls.ts';

for (const url of [
  'https://youtube.com/watch?v=fixture',
  'https://www.youtube.com/watch?v=fixture',
  'https://m.youtube.com/watch?v=fixture',
  'https://music.youtube.com/watch?v=fixture',
  'https://youtu.be/fixture',
  'https://www.youtu.be/fixture',
  'HTTPS://WWW.YOUTUBE.COM/watch?v=fixture',
  'http://youtube.com/watch?v=fixture',
]) {
  test(`YouTube domain boundary accepts ${url}`, () => assert.equal(isYoutubeUrl(url), true));
}

for (const url of [
  'https://evilyoutube.com/watch?v=fixture',
  'https://notyoutu.be/fixture',
  'https://sub.evilyoutube.com/watch?v=fixture',
  'https://youtube.com.example.org/watch?v=fixture',
  'https://youtu.be.example.org/fixture',
  'https://youtube.com@evil.example/fixture',
  'https://example.org/?next=https://youtube.com/watch',
  'https://example.org/youtube.com/watch',
  'https://127.0.0.1/youtube.com',
  'https://youtube.com./watch?v=fixture',
  'file://youtube.com/watch',
  'ftp://youtube.com/watch',
  'not a URL',
  '/watch?v=fixture',
  '',
]) {
  test(`Non-YouTube URL is not classified as transcript source: ${url}`, () => assert.equal(isYoutubeUrl(url), false));
}

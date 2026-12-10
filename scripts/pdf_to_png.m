#import <AppKit/AppKit.h>
#import <Foundation/Foundation.h>
#import <Quartz/Quartz.h>

#include <math.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, const char* argv[]) {
    @autoreleasepool {
        if (argc < 3 || argc > 4) {
            fprintf(stderr, "Usage: %s <input.pdf> <output_dir> [scale=2.0]\n", argv[0]);
            return 1;
        }

        NSString* inPath = [NSString stringWithUTF8String:argv[1]];
        NSString* outDir = [NSString stringWithUTF8String:argv[2]];
        CGFloat scale = (argc == 4) ? strtod(argv[3], NULL) : 2.0;
        if (scale <= 0.0) {
            scale = 2.0;
        }

        NSFileManager* fm = [NSFileManager defaultManager];
        NSError* dirErr = nil;
        if (![fm createDirectoryAtPath:outDir
                withIntermediateDirectories:YES
                                 attributes:nil
                                      error:&dirErr]) {
            fprintf(stderr, "Error creating output dir '%s': %s\n",
                    [outDir UTF8String],
                    [[dirErr localizedDescription] UTF8String]);
            return 2;
        }

        NSURL* pdfURL = [NSURL fileURLWithPath:inPath];
        PDFDocument* doc = [[PDFDocument alloc] initWithURL:pdfURL];
        if (!doc) {
            fprintf(stderr, "Error: could not open PDF '%s'\n", [inPath UTF8String]);
            return 3;
        }

        NSUInteger pageCount = [doc pageCount];
        if (pageCount == 0) {
            fprintf(stderr, "Error: PDF '%s' has 0 pages\n", [inPath UTF8String]);
            return 4;
        }

        int widthDigits = (pageCount >= 100) ? 3 : 2;
        for (NSUInteger i = 0; i < pageCount; ++i) {
            PDFPage* page = [doc pageAtIndex:i];
            NSRect box = [page boundsForBox:kPDFDisplayBoxMediaBox];
            int pixelW = (int)llround(box.size.width * scale);
            int pixelH = (int)llround(box.size.height * scale);
            if (pixelW <= 0 || pixelH <= 0) {
                fprintf(stderr, "Error: invalid bounds on page %lu\n", (unsigned long)(i + 1));
                return 5;
            }

            NSBitmapImageRep* rep = [[NSBitmapImageRep alloc]
                initWithBitmapDataPlanes:NULL
                              pixelsWide:pixelW
                              pixelsHigh:pixelH
                           bitsPerSample:8
                         samplesPerPixel:4
                                hasAlpha:YES
                                isPlanar:NO
                          colorSpaceName:NSCalibratedRGBColorSpace
                             bytesPerRow:0
                            bitsPerPixel:0];
            if (!rep) {
                fprintf(stderr, "Error: bitmap allocation failed on page %lu\n", (unsigned long)(i + 1));
                return 6;
            }

            NSGraphicsContext* ctx = [NSGraphicsContext graphicsContextWithBitmapImageRep:rep];
            [NSGraphicsContext saveGraphicsState];
            [NSGraphicsContext setCurrentContext:ctx];

            CGContextRef cg = [ctx CGContext];
            CGContextSetRGBFillColor(cg, 1.0, 1.0, 1.0, 1.0);
            CGContextFillRect(cg, CGRectMake(0.0, 0.0, (CGFloat)pixelW, (CGFloat)pixelH));
            CGContextScaleCTM(cg, scale, scale);
            CGContextTranslateCTM(cg, -box.origin.x, -box.origin.y);
            [page drawWithBox:kPDFDisplayBoxMediaBox toContext:cg];

            [NSGraphicsContext restoreGraphicsState];

            NSData* pngData = [rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
            if (!pngData) {
                fprintf(stderr, "Error: PNG encoding failed on page %lu\n", (unsigned long)(i + 1));
                return 7;
            }

            NSString* fmt = [NSString stringWithFormat:@"page-%%0%dlu.png", widthDigits];
            NSString* fileName = [NSString stringWithFormat:fmt, (unsigned long)(i + 1)];
            NSString* outPath = [outDir stringByAppendingPathComponent:fileName];
            if (![pngData writeToFile:outPath atomically:YES]) {
                fprintf(stderr, "Error: failed writing '%s'\n", [outPath UTF8String]);
                return 8;
            }
        }

        printf("Rendered %lu page(s) from %s -> %s\n",
               (unsigned long)pageCount, [inPath UTF8String], [outDir UTF8String]);
    }
    return 0;
}

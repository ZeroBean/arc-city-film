#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <CoreText/CoreText.h>
#import <CoreGraphics/CoreGraphics.h>
#import <ImageIO/ImageIO.h>
#include <vector>
#include <string>
#include <cstdio>
#include <cmath>
using namespace std;

struct Shot {int start; const char* name; const char* plate; int top, bottom, crest; float width; int dark; float steam; int effect;};
static Shot film[] = {
#include "film.h"
};
struct Params {
 int width,height,frame,scene;
 float sec,duration,top,bottom;
 float crest,span,dark,steam;
};
static id<MTLDevice> GPU;
static id<MTLTexture> texture(int w,int h,void *data){
 auto desc=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:w height:h mipmapped:NO];
 desc.usage=MTLTextureUsageShaderRead;
 id<MTLTexture> tex=[GPU newTextureWithDescriptor:desc];
 [tex replaceRegion:MTLRegionMake2D(0,0,w,h) mipmapLevel:0 withBytes:data bytesPerRow:4*w];
 return tex;
}
static CGContextRef graphics(int w,int h,void *data) {
 auto cs=CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
 auto ctx=CGBitmapContextCreate(data,w,h,8,w*4,cs,(CGBitmapInfo)kCGImageAlphaPremultipliedLast|(CGBitmapInfo)kCGBitmapByteOrder32Big);
 CGColorSpaceRelease(cs);return ctx;
}
static id<MTLTexture> load(const char *name){
 NSString *path=[NSString stringWithFormat:@"plates/%s",name];
 NSURL *url=[NSURL fileURLWithPath:path];
 auto source=CGImageSourceCreateWithURL((__bridge CFURLRef)url,nil);
 if(!source){fprintf(stderr,"Missing %s\n",name);exit(1);}
 auto img=CGImageSourceCreateImageAtIndex(source,0,NULL);
 int w=(int)CGImageGetWidth(img),h=(int)CGImageGetHeight(img);
 vector<unsigned char> pixels(4*w*h);auto ctx=graphics(w,h,pixels.data());
 CGContextDrawImage(ctx,CGRectMake(0,0,w,h),img);
 CGContextRelease(ctx);CGImageRelease(img);CFRelease(source);
 return texture(w,h,pixels.data());
}
// All type drawn separately from the photographic plates for consistent metrics.
static id<MTLTexture> type(const char *name, float px,float spacing, bool city=false, bool closing=false){
 const int w=1792,h=320;
 vector<unsigned char> pixels(4*w*h);auto c=graphics(w,h,pixels.data());
 auto font=CTFontCreateWithName(city?CFSTR("HelveticaNeue-Light"):CFSTR("STSongti-SC-Bold"),px*2,NULL);
 NSString *ns=[NSString stringWithUTF8String:name];
 NSDictionary *attrs=@{(__bridge id)kCTFontAttributeName:(__bridge id)font,
 (__bridge id)kCTForegroundColorFromContextAttributeName:@YES,
 (__bridge id)kCTKernAttributeName:@(2*spacing)};
 NSAttributedString* att=[[NSAttributedString alloc]initWithString:ns attributes:attrs];
 auto line=CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)att);
 CGContextSetRGBFillColor(c,1,1,1,1);
 CGContextSetShouldAntialias(c,true);
 CGContextSetTextMatrix(c,CGAffineTransformIdentity);
 auto r=CTLineGetBoundsWithOptions(line,kCTLineBoundsUseGlyphPathBounds);
 if(r.size.width>w-16||r.size.height>h-16){fprintf(stderr,"Title does not fit: %s\n",name);exit(1);}
 if(!city && !closing) CGContextScaleCTM(c,.81,1.);
 CGContextSetTextPosition(c,w/2/((city||closing)?1.:.81)-CGRectGetMidX(r),h/2-CGRectGetMidY(r));
 CTLineDraw(line,c);
 CGContextRelease(c);CFRelease(font);CFRelease(line);
 return texture(w,h,pixels.data());
}

int main(int argc,char**argv){@autoreleasepool{
 GPU=MTLCreateSystemDefaultDevice();
 if(!GPU){fprintf(stderr,"This compositor requires Metal\n");return 1;}
 id<MTLCommandQueue> queue=[GPU newCommandQueue];
 NSError *error=nil;
 NSString *code=[NSString stringWithContentsOfFile:@"src/scene.metal" encoding:NSUTF8StringEncoding error:&error];
 id<MTLLibrary> lib=[GPU newLibraryWithSource:code options:nil error:&error];
 if(!lib){NSLog(@"%@",error);return 1;}
 auto pipeline=[GPU newComputePipelineStateWithFunction:[lib newFunctionWithName:@"render"] error:&error];
 if(!pipeline){NSLog(@"%@",error);return 1;}
 int w=argc>1?atoi(argv[1]):1920, h=w*9/16;
 vector<int> frames;
 if(argc>2) { for(int j=2;j<argc;j++)frames.push_back(atoi(argv[j])); }
 else for(int t=0;t<500;t++)frames.push_back(t);
 int last=-1;
 id<MTLTexture> plate=nil, title=nil;
 id<MTLBuffer> out=[GPU newBufferWithLength:w*h*4 options:MTLResourceStorageModeShared];
 id<MTLTexture> calligraphy=nil;
 id<MTLTexture> city=type("Guangzhou",40,.75,true);
 for(int k:frames){@autoreleasepool{
   if(k<0 || k>=500)return 3;
   int idn=0;while( film[idn+1].start<=k)idn++;
   auto shot=film[idn];
   if(last!=idn){
    if(last<0||strcmp(film[last].plate,shot.plate)!=0)plate=load(shot.plate);
    title=type(shot.name,shot.effect==37?102:92,shot.effect==37?6:30.0f,false,shot.effect==37);last=idn;
    fprintf(stderr,"%3d %s\n",k,shot.name);
   }
   Params args={w,h,k,shot.effect,(k-shot.start)/25.f,(film[idn+1].start-shot.start)/25.f,
      float(shot.top),float(shot.bottom),float(shot.crest),shot.width,float(shot.dark),shot.steam};
   if(idn==37 && !calligraphy){
     calligraphy=load("brush.png");
   }
   auto cmd=[queue commandBuffer];
   auto e=[cmd computeCommandEncoder];
   [e setComputePipelineState:pipeline];
   [e setTexture:city atIndex:3];[e setTexture:plate atIndex:0];[e setTexture:title atIndex:1];
   [e setBuffer:out offset:0 atIndex:0];[e setTexture:(calligraphy?calligraphy:plate) atIndex:2];
   [e setBytes:&args length:sizeof(args) atIndex:1];
   [e dispatchThreads:MTLSizeMake(w,h,1) threadsPerThreadgroup:MTLSizeMake(16,16,1)];
   [e endEncoding];[cmd commit];[cmd waitUntilCompleted];
   if(cmd.error){NSLog(@"%@",cmd.error);return 1;}
   if(fwrite([out contents],4,w*h,stdout)!=w*h)return 2;
 }}
}return 0;}

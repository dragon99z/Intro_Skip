from PIL import Image
import pathlib
import imagehash
import os
import shutil
import time
import subprocess
import pickle
import numpy as np
from functools import partial
from multiprocessing import Pool, freeze_support

def reCreateFolders(comp_rehash=False):
    if(not os.path.isdir('./temp')):
        os.mkdir("temp")
    if(not os.path.isdir('./out')):
        os.mkdir("out")
    if(os.path.isdir('./out_frames')):
        if not len(os.listdir('./out_frames')) == 0:
            shutil.rmtree('./out_frames', ignore_errors=False, onerror=None)
            os.mkdir("out_frames")
    else:
        os.mkdir("out_frames")
    if(os.path.isdir('./tmp_frames')):    
        if not len(os.listdir('./tmp_frames')) == 0:
            shutil.rmtree('./tmp_frames', ignore_errors=False, onerror=None)
            os.mkdir("tmp_frames")
    else:
        os.mkdir("tmp_frames")
    if comp_rehash:
        if(os.path.isdir('./comp_tmp_frames')):    
            if not len(os.listdir('./comp_tmp_frames')) == 0:
                shutil.rmtree('./comp_tmp_frames', ignore_errors=False, onerror=None)
                os.mkdir("comp_tmp_frames")
        else:
            os.mkdir("comp_tmp_frames")

    if(not os.path.isdir('./vid_hashes')):    
        os.mkdir("vid_hashes")
            
    if(not os.path.isdir('./same_vid_hashes')):    
        os.mkdir("same_vid_hashes")

    if(not os.path.isdir('./same_vid_frames')):    
        os.mkdir("same_vid_frames")

def getFps(dir_path,filename):
    count = 0
    for path in os.scandir(dir_path):
        if path.is_file():
            count += 1
    return (count / get_length(filename))

def getFiles(dir_path,ext=""):
    res = []
    for file in os.listdir(dir_path):
        if ext != "":
            if file.endswith(ext):
                res.append(file)
        else:
            res.append(file)
    return res

def get_length(filename):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                             "format=duration", "-of",
                             "default=noprint_wrappers=1:nokey=1", filename],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT)
    return float(result.stdout)

def chunks(xs, n):
    n = max(1, n)
    return (xs[i:i+n] for i in range(0, len(xs), n))

def hash_video(files,path):
    comp_data = {}
    for i in range(0,len(files)):
        file = files[i]
        hash = imagehash.phash(Image.open('{}/{}'.format(path,file)))
        comp_data[i+1] = str(hash)
    return comp_data

def hash_saving(path,list_name):
    data = []
    with Pool(threads) as p:
        files = getFiles("./{}".format(path),".png")
        fmap = p.map(partial(hash_video,path=path) , np.array_split(files, threads))
        for l in fmap:
            for i in l:
                data.append(l.get(i))
        with open('{}.data'.format(list_name), 'wb') as filehandle:
            pickle.dump(data, filehandle)             

def hash_comp(vid_hash_arry:list,dif:int,comp_hash_arry:list):
    same_frames = []
    for vid in vid_hash_arry:
        vid_hash = imagehash.hex_to_hash(vid)
        for comp in comp_hash_arry:
            comp_hash = imagehash.hex_to_hash(comp)
            if vid_hash - comp_hash <= dif:
                same_frames.append(str(vid_hash))
                comp_hash_arry.remove(comp)
                break
    return same_frames

def hash_comp_pool(diff,comp_list,vid_list):
    data = []
    with Pool(threads) as p:
        vid_ary = np.array_split(np.array(vid_list), threads)
        fmap = p.map(partial(hash_comp,comp_hash_arry=comp_list,dif=diff), vid_ary)
        for l in fmap:
            data += l
    return data

def remove_duplicates(x):
    res = []
    for i in x:
        if i not in res:
            res.append(i)
    return res

def getSeconds(frames,fps):
    return frames/fps

def getFrames(sec,fps):
    return sec*fps

def getinoutSeconds(hashes,vid,frames):
    fps = (len(hashes) / get_length(vid))
    start_time = []
    first = False
    start_sec = 0
    last_frame = 0
    frame_counder = 0
    hit = False
    frame_hit = 0
    sec_hit = 0
    for i in range(0,len(frames)):
            frame_hash = hashes[frames[i]]
            same_frame = frames[i]
            if(frame_hash != '0000000000000000'):
                sec_mills = getSeconds(same_frame,fps)
                sec = int(same_frame/fps)
                if same_frame != 0 and (last_frame == 0 or ((last_frame <= frames[i]-1 and last_frame >= frames[i]-fps) and frames[i]-1 > 0)):
                    last_frame = same_frame
                    if sec_mills-start_sec > 110:
                        first = False
                    if not first:
                        start_sec = sec_mills
                    first = True
                    frame_counder+=1
                else:
                    frame_counder=0
                    first = False
                    last_frame = 0

                if frame_counder >= 1500:
                    frame_hit = frame_counder
                    sec_hit = sec_mills
                    hit = True
                else: 
                    hit = False

                if i >= len(frames)-1:
                    hit = False

                
                if (not hit and frame_hit > 1500) or (i == len(frames) and hit):
                    start_time.append(start_sec)
                    start_time.append(sec_hit)
                    frame_counder = 0
                    last_frame = 0
                    first = False
                    frame_hit = 0
                    start_sec = 0

                
            elif hit and frame_hit > 1500:
                start_time.append(start_sec)
                start_time.append(sec_hit)
                frame_counder = 0
                last_frame = 0
                first = False
                frame_hit = 0
                start_sec = 0
            else:
                frame_counder = 0
                last_frame = 0
                first = False
                frame_hit = 0
                start_sec = 0

    return start_time

def cutVideo(path,name,cut_start,cut_end,outro=False): 
    fullpath="{}/{}".format(path,name)
    suffix = pathlib.Path(fullpath).suffix
    cliplen = get_length(fullpath)
    print(str(cliplen))

    print(cut_start)

    print(cut_end)

    if outro:

        first_cut = rf'ffmpeg -loglevel quiet -nostats -hide_banner -ss 00:00:00 -i "{fullpath}" -vcodec copy -acodec copy -t {cut_start} -y "out\cut_{name}"'

        wr = rf"(echo {first_cut} & echo del temp\list.txt)>temp\list.cmd"

    else:
        if cut_start > 5:
            os.system(f"(echo file '1{suffix}' & echo file '2{suffix}' )>temp\list.txt")
                
            first_cut = rf'ffmpeg -loglevel quiet -nostats -hide_banner -ss 00:00:00 -i "{fullpath}" -t {cut_start} -vcodec copy -acodec copy -y temp\1{suffix}'

            second_cut = rf'ffmpeg -loglevel quiet -nostats -hide_banner -ss {cut_end} -i "{fullpath}" -t {cliplen} -vcodec copy -acodec copy -y temp\2{suffix}'

            end_cut = rf'ffmpeg -loglevel quiet -nostats -hide_banner -f concat -safe 0 -i temp\list.txt -c copy -y "out\{name}"'

            wr = rf"(echo {first_cut} & echo {second_cut} & echo {end_cut} & echo del temp\list.txt & echo del temp\1{suffix} & echo del temp\2{suffix})>temp\list.cmd"
        else:

            second_cut = rf'ffmpeg -loglevel quiet -nostats -hide_banner -ss {cut_end} -i "{fullpath}" -t {cliplen} -vcodec copy -acodec copy -y "out\{name}"'

            wr = rf"(echo {second_cut} & echo del temp\list.txt)>temp\list.cmd"

    os.system(wr)
    os.system("temp\list.cmd")
    os.system("del temp\list.cmd")

def main():
    if(rehash_comp_intro):
            reCreateFolders(comp_rehash=rehash_comp_intro)
            print("Extracting frames from {}".format(comp_intro_video_name))
            os.system('ffmpeg -loglevel quiet -nostats -hide_banner -c:v h264_cuvid -i "{}/{}" -qscale:v 1 -qmin 1 -qmax 1 -fps_mode passthrough comp_tmp_frames/frame%08d.png'.format(comp_intro_path,comp_intro_video_name))
            time.sleep(1)
            print("Hashing {}".format(comp_intro_video_name))
            hash_saving("comp_tmp_frames","comp_intro_hash")
            time.sleep(1)
    if(rehash_comp_outro):
            reCreateFolders(comp_rehash=rehash_comp_outro)
            print("Extracting frames from {}".format(comp_outro_video_name))
            os.system('ffmpeg -loglevel quiet -nostats -hide_banner -c:v h264_cuvid -i "{}/{}" -qscale:v 1 -qmin 1 -qmax 1 -fps_mode passthrough comp_tmp_frames/frame%08d.png'.format(comp_outro_path,comp_outro_video_name))
            time.sleep(1)
            print("Hashing {}".format(comp_outro_video_name))
            hash_saving("comp_tmp_frames","comp_outro_hash")
            time.sleep(1)
    if(rehash_vid):        
        for i in range(start_num, max_num):
            name = video_name.replace("#$#",str(i))
            print("Extracting frames from {}".format(name))
            os.system('ffmpeg -loglevel quiet -nostats -hide_banner -c:v h264_cuvid -i "{}/{}" -qscale:v 1 -qmin 1 -qmax 1 -fps_mode passthrough tmp_frames/frame%08d.png'.format(vid_path,name))
            time.sleep(1)
            print("Hashing {}".format(name))
            name_without_ext = pathlib.Path(name).stem
            hash_saving("tmp_frames","vid_hashes/{}_hash".format(name_without_ext))
            time.sleep(1)
            reCreateFolders()
    if(gen_comp):
        vid_arry = []
        for ep in eps:
            name = video_name.replace("#$#",ep)
            name_without_ext = pathlib.Path(name).stem
            vid_arry.append( pickle.load(open('vid_hashes/{}_hash.data'.format(name_without_ext),'rb')))
        print("Comparing hashes for {} and {}".format(vid_arry[0],vid_arry[1]))
        dat = hash_comp_pool(dif,vid_arry[0],vid_arry[1])
        print("Saving comp hashes")
        with open('comp_hash.data'.format(name_without_ext), 'wb') as filehandle:
                pickle.dump(dat, filehandle)

    comp_intro_list = pickle.load(open('comp_intro_hash.data','rb'))
    comp_outro_list = pickle.load(open('comp_outro_hash.data','rb'))
    if(recomp_vid):
        for i in range(start_num, max_num):
            name = video_name.replace("#$#",str(i))
            name_without_ext = pathlib.Path(name).stem
            vid_list = pickle.load(open('vid_hashes/{}_hash.data'.format(name_without_ext),'rb'))
            print("Comparing intro hashes for {}".format(name))
            dat_intro = hash_comp_pool(dif,comp_intro_list,vid_list)

            print("Saving intro hashes for {}".format(name))
            with open('same_vid_hashes/same_hashes_intro_{}.data'.format(name_without_ext), 'wb') as filehandle:
                pickle.dump(dat_intro, filehandle)

            print("Comparing outro hashes for {}".format(name))
            dat_ourto = hash_comp_pool(dif,comp_outro_list,vid_list)

            print("Saving outro hashes for {}".format(name))
            with open('same_vid_hashes/same_hashes_outro_{}.data'.format(name_without_ext), 'wb') as filehandle:
                pickle.dump(dat_ourto, filehandle)
    if(reframes_vid):
        for i in range(start_num, max_num):
            name = video_name.replace("#$#",str(i))
            name_without_ext = pathlib.Path(name).stem
            vid_list = pickle.load(open('vid_hashes/{}_hash.data'.format(name_without_ext),'rb'))
            dat_intro = pickle.load(open('same_vid_hashes/same_hashes_intro_{}.data'.format(name_without_ext),'rb'))
            dat_ourto = pickle.load(open('same_vid_hashes/same_hashes_outro_{}.data'.format(name_without_ext),'rb'))
            frames_intro = []
            frames_outro = []
            print("Comparing intro frames for {}".format(name))
            for vid in range(0,len(vid_list)):
                for d in dat_intro:
                    if d == vid_list[vid]:
                        frames_intro.append(vid)
                        dat_intro.remove(d)
                        break
            
            print("Saving intro frames for {}".format(name))
            with open('same_vid_frames/same_frames_intro_{}.data'.format(name_without_ext), 'wb') as filehandle:
                pickle.dump(remove_duplicates(frames_intro), filehandle)


            print("Comparing outro frames for {}".format(name))
            for vid in range(0,len(vid_list)):
                for d in dat_ourto:
                    if d == vid_list[vid]:
                        frames_outro.append(vid)
                        dat_ourto.remove(d)
                        break
            
            print("Saving outro frames for {}".format(name))
            with open('same_vid_frames/same_frames_outro_{}.data'.format(name_without_ext), 'wb') as filehandle:
                pickle.dump(remove_duplicates(frames_outro), filehandle)

    if(cut_vid):
        for i in range(start_num, max_num):
            cutting_intro = False
            name = video_name.replace("#$#",str(i))
            name_without_ext = pathlib.Path(name).stem
            vid_list = pickle.load(open('vid_hashes/{}_hash.data'.format(name_without_ext),'rb'))
            frames_intro = pickle.load(open('same_vid_frames/same_frames_intro_{}.data'.format(name_without_ext),'rb'))
            frames_outro = pickle.load(open('same_vid_frames/same_frames_outro_{}.data'.format(name_without_ext),'rb'))
            print("Calculating intro for {}".format(name))
            start_sec = getinoutSeconds(vid_list,"{}/{}".format(vid_path,name),frames_intro)
            time.sleep(1)
            copyed = False
            if(len(start_sec) > 1):
                start_intro,end_intro = start_sec[0],start_sec[1]
            elif(len(start_sec) == 1):
                start_intro,end_intro = start_sec[0],0
            elif(len(start_sec) == 0):
                start_intro,end_intro = 0,0
            print("Intro {}-{}".format(start_intro,end_intro))

            if not (start_intro == 0 and end_intro == 0):
                print("Cutting intro from {}".format(name))
                cutVideo(vid_path,name,start_intro,end_intro)
                cutting_intro = True
                copyed = True
            else:
                print("Skipping {} because nothing to cut".format(name))
                shutil.copyfile("{}/{}".format(vid_path,name), "./out/{}".format(name))
                copyed = True

            print("Calculating outro for {}".format(name))
            end_sec = getinoutSeconds(vid_list,"{}/{}".format(vid_path,name),frames_outro)
            time.sleep(1)
            if(len(end_sec) > 1):
                start_outro,end_outro = end_sec[0],end_sec[1]
            elif(len(end_sec) == 1):
                start_outro,end_outro = end_sec[0],0
            elif(len(end_sec) == 0):
                start_outro,end_outro = 0,0

            print("Outro {}-{}".format(start_outro,end_outro))
            if not (start_outro == 0 and end_outro == 0):
                print("Cutting outro from {}".format(name))
                if(cutting_intro):
                    cut_dif = end_intro - start_intro
                    cutVideo("./out",name,start_outro-cut_dif,end_outro-cut_dif)
                else: 
                    cutVideo(vid_path,name,start_outro,end_outro)
                copyed = True
            elif cut_last_min:
                if i >= cut_last_min and i <= cut_last_max:
                    if(cutting_intro):
                        length = get_length("./out/{}".format(name))
                        cut_dif = length - cut_last_sec
                        cutVideo("./out",name,cut_dif,length,True)
                    else: 
                        length = get_length("{}/{}".format(vid_path,name))
                        cut_dif = length - cut_last_sec
                        cutVideo(vid_path,name,cut_dif,length,True)
                    
            elif copyed == False:
                print("Skipping {} because nothing to cut".format(name))
                shutil.copyfile("{}/{}".format(vid_path,name), "./out/{}".format(name))

if(__name__ == "__main__"):
    freeze_support()
    gen_comp = input('Generate comp hashes form other videos? (y/n): ').lower().strip() == 'y'
    if not gen_comp:
        rehash_comp_intro = input('Rehash Intro comp Video? (y/n): ').lower().strip() == 'y'
        rehash_comp_outro = input('Rehash Outro comp Video? (y/n): ').lower().strip() == 'y'
    else:
        rehash_comp_intro = False
        rehash_comp_outro = False
    rehash_vid = input('Rehash Videos? (y/n): ').lower().strip() == 'y'
    recomp_vid = input('Recompare hashes Videos? (y/n): ').lower().strip() == 'y'
    reframes_vid = input('Recompare Frames Videos? (y/n): ').lower().strip() == 'y'
    cut_vid = input('Automatically Cut Videos? (y/n): ').lower().strip() == 'y'
    if cut_vid:
        cut_last = input('Automatically remove last seconds of Videos if outro not found? (y/n): ').lower().strip() == 'y'
        if cut_last:
            cut_last_sec = input('Video cut sec: ')
            if cut_last_sec.isdigit():
                cut_last_sec = int(cut_last_sec)
            else:
                print("cut sec must be a number")
                exit()
            cut_last_min = input('Video cut start: ')
            if cut_last_min.isdigit():
                cut_last_min = int(cut_last_min)
            else:
                print("cut start must be a number")
                exit()
            cut_last_max = input('Video cut end: ')
            if cut_last_max.isdigit():
                cut_last_max = int(cut_last_max)+1
            else:
                print("cut end must be a number")
                exit()
    if(recomp_vid):
        dif = input("Difference: ")
        if dif.isdigit():
            dif = int(dif)
        else:
            print("Difference must be a number")
            exit()
    if(rehash_comp_intro or rehash_vid or recomp_vid):
        threads = input("Threads: ")
        if threads.isdigit():
            threads = int(threads)
        else:
            print("Threads must be a number")
            exit()
    if(rehash_comp_intro):
        comp_intro_path = input('Comp Intro Video Path: ')
        print(getFiles(comp_intro_path))
        comp_intro_video_name = input("Compersion Intro Video Name with extention:")
    if(rehash_comp_outro):
        comp_outro_path = input('Comp Intro Video Path: ')
        print(getFiles(comp_outro_path))
        comp_outro_video_name = input("Compersion Outro Video Name with extention:")
    if(rehash_vid or cut_vid):
        vid_path = input('Video Path: ')
        print(getFiles(vid_path))
    if(rehash_vid or recomp_vid or reframes_vid or cut_vid):
        video_name = input("Video Name with extention (replace ep number with #$#):")
    if gen_comp:
        comp_video_ep = input("Two Episode numbers to generate comp hashes form (seperated by ,):")
        eps = comp_video_ep.replace(" ","").split(",")
        if not len(eps) == 2:
            print("You need to input 2 episode numbers!")
            exit()
    start_num = input("Video Start Number: ")
    if start_num.isdigit():
        start_num = int(start_num)
    else:
        print("Video Start Number must be a number")
        exit()
    max_num = input("Video Max Number: ")
    if max_num.isdigit():
        max_num = int(max_num)+1
    else:
        print("Video Max Number must be a number")
        exit()
    main()
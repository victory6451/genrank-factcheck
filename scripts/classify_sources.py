#!/usr/bin/env python3
"""인용 출처 도메인 분류 파이프라인.

GenRank API 스냅샷(snapshot.json)에 등장하는 모든 인용 도메인을 6개 버킷으로 분류한다.

버킷
  public    공공·공식기관      (.go.kr/.or.kr/.ac.kr/.gov 등, 정부·공공기관·협회·학회·대학병원)
  media     언론·전문지        (언론사, 의학·법률 전문지, 학술지)
  community 커뮤니티·블로그   (네이버 블로그·카페·지식iN, 티스토리, 유튜브, SNS, 정보성 블로그)
  platform  상업·중개 플랫폼   (네이버 지도·플레이스, 뷰티/병원 예약, 학원·부동산·보험 비교·중개)
  own       자사 공식 홈페이지(병원·법무법인·노무법인·학원·보험사·부동산 등 당사자 홈페이지)
  other     기타·미분류        (백과, 측정·랭킹 플랫폼, 분류 근거 부족)

각 도메인에 대해 (bucket, reason_code, confidence) 를 돌려준다.
규칙 우선순위:
  1) 명시적 예외/목록(EXPLICIT)
  2) 공공 TLD(.go.kr, .or.kr, .ac.kr, .gov, .mil.kr, .re.kr, .edu)
  3) 언론 목록
  4) 커뮤니티·블로그 서브도메인/플랫폼
  5) 중개·디렉터리 플랫폼 목록
  6) 자사 사이트 목록
  7) 제목·도메인 휴리스틱(제공자 표지 → own, 정보성 표지 → community)
  8) 기본값(업체 도메인 → own, 그 외 → other)
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BUCKETS = {
    "public":    {"label": "공공·공식기관",       "short": "공공·공식"},
    "media":     {"label": "언론·전문지",         "short": "언론·전문지"},
    "community": {"label": "커뮤니티·블로그·SNS", "short": "커뮤니티·블로그"},
    "platform":  {"label": "상업·중개 플랫폼",    "short": "상업·중개"},
    "own":       {"label": "자사 공식 홈페이지",  "short": "자사 홈페이지"},
    "other":     {"label": "기타·미분류",         "short": "기타"},
}
BUCKET_ORDER = ["public", "media", "community", "platform", "own", "other"]

REASONS = {
    "public_tld": "공공기관 도메인(.go.kr·.or.kr·.ac.kr·.gov 등)",
    "public_list": "정부·공공기관·협회·학회·대학병원 공식 도메인",
    "media_list": "언론사·전문지·학술지 도메인",
    "community_prefix": "블로그·카페·지식iN 하위 도메인",
    "community_list": "커뮤니티·블로그·SNS·동영상 플랫폼",
    "platform_list": "포털·예약·중개·디렉터리 플랫폼",
    "own_list": "해당 사업자·기업의 자사 홈페이지",
    "provider_title": "페이지 제목의 의료·법률·교육 기관 표지 → 자사 홈페이지 추정",
    "info_blog_title": "제목이 후기·순위·비교·추천·총정리 등 정보성 → 블로그 추정",
    "business_default": "개별 업체 도메인 기본값 → 자사 홈페이지 추정",
    "other_special": "백과·측정 플랫폼 등 별도 분류",
    "unclassified": "분류 근거 부족",
}

# ---------------------------------------------------------------- explicit lists
EXPLICIT = {
    # 특수
    "genrank.com": ("other", "other_special", "high", "측정·순위 인덱스 플랫폼(GenRank.com 자체)"),
    "en.wikipedia.org": ("other", "other_special", "high", "백과사전(위키백과)"),
    # 대학병원·공공의료(도메인 TLD로 잡히지 않는 곳)
    "dental.severance.healthcare": ("public", "public_list", "high", "세브란스 치과대학병원"),
    "gs.severance.healthcare": ("public", "public_list", "high", "강남세브란스병원"),
    "samsunghospital.com": ("public", "public_list", "high", "삼성서울병원"),
    "yonseidmc.com": ("public", "public_list", "medium", "연세대학교 의과대학 스포츠의학 클리닉"),
    "pnudh.co.kr": ("public", "public_list", "high", "부산대학교치과병원"),
    "britishcouncil.kr": ("public", "public_list", "high", "영국문화원(British Council)"),
    # 언론·전문지·학술지
    "dnews.co.kr": ("media", "media_list", "high", "대한경제"),
    "legaltimes.co.kr": ("media", "media_list", "high", "법률신문"),
    "mdtoday.co.kr": ("media", "media_list", "high", "의학신문 계열 의료 전문지"),
    "medicaltimes.com": ("media", "media_list", "high", "의학신문"),
    "psychiatricnews.net": ("media", "media_list", "medium", "정신의학 전문지"),
    "khan.co.kr": ("media", "media_list", "high", "경향신문"),
    "joongang.co.kr": ("media", "media_list", "high", "중앙일보"),
    "biz.chosun.com": ("media", "media_list", "high", "조선비즈"),
    "chosun.com": ("media", "media_list", "high", "조선일보"),
    "magazine.hankyung.com": ("media", "media_list", "high", "한경매거진"),
    "stock.mk.co.kr": ("media", "media_list", "high", "매일경제"),
    "view.asiae.co.kr": ("media", "media_list", "high", "아시아경제"),
    "donga.com": ("media", "media_list", "high", "동아일보"),
    "it.donga.com": ("media", "media_list", "high", "동아일보 IT"),
    "ajunews.com": ("media", "media_list", "high", "아주경제"),
    "koreadaily.com": ("media", "media_list", "high", "미주 한국일보"),
    "rabbit.koreatimes.com": ("media", "media_list", "high", "코리아타임스"),
    "news.jkn.co.kr": ("media", "media_list", "high", "재경일보"),
    "arunews.com": ("media", "media_list", "high", "아리뉴스(부동산 전문지)"),
    "sisanewszine.co.kr": ("media", "media_list", "medium", "시사 전문지"),
    "housingherald.co.kr": ("media", "media_list", "medium", "하우징헤럴드(주택 전문지)"),
    "m.thepowernews.co.kr": ("media", "media_list", "medium", "더파워뉴스"),
    "dtoday.co.kr": ("media", "media_list", "medium", "디지털투데이"),
    "opinionnews.co.kr": ("media", "media_list", "medium", "오피니언뉴스"),
    "jamanetwork.com": ("media", "media_list", "high", "JAMA(미국의사협회지, 학술지)"),
    "aafp.org": ("media", "media_list", "high", "미국가정의학회 학술지(AAFP)"),
    "dailysecu.com": ("media", "media_list", "medium", "데일리시큐"),
    "dailypop.kr": ("media", "media_list", "medium", "데일리팝"),
    "k-health.com": ("media", "media_list", "medium", "헬스케어 전문 매체"),
    "kjob.news": ("media", "media_list", "medium", "지역·일자리 뉴스 매체"),
    "koreayouthdaily.com": ("media", "media_list", "low", "뉴스형 도메인(언론 추정)"),
    "themosttimes.co.kr": ("media", "media_list", "medium", "지역 인터뷰 기사 매체"),
    "socialvalue.kr": ("media", "media_list", "medium", "소셜밸류(임팩트 전문 매체)"),
    "hosu-news.com": ("media", "media_list", "low", "뉴스형 도메인"),
    "kairnews.com": ("media", "media_list", "low", "소비자산업평가 관련 뉴스 매체"),
    # 정보성 블로그·컨텐츠 사이트 (제목만으로는 잡히지 않는 것)
    "ryoenjoy.com": ("community", "info_blog_title", "medium", "개인 체험·후기 블로그"),
    "mhb-blog.com": ("community", "info_blog_title", "medium", "금리 정보 블로그"),
    "tilnote.io": ("community", "info_blog_title", "low", "개인 기록·정보 블로그"),
    "jinblog.kr": ("community", "info_blog_title", "medium", "금융 정보 블로그"),
    "lopecat.com": ("community", "info_blog_title", "medium", "생활 정보 블로그"),
    "welfarehello.com": ("community", "info_blog_title", "medium", "복지 정보 블로그"),
    "bokjiplus.com": ("community", "info_blog_title", "medium", "복지 정보 블로그"),
    "orzo.kr": ("community", "info_blog_title", "medium", "정보성 블로그"),
    "justinfo.co.kr": ("community", "info_blog_title", "medium", "정보성 블로그"),
    "googongsoo.com": ("community", "info_blog_title", "medium", "지역 추천 정보 블로그"),
    "rankmin.com": ("community", "info_blog_title", "medium", "순위·비교 정보 블로그"),
    "schoolm.co.kr": ("community", "info_blog_title", "medium", "학부모 비교 정보 블로그"),
    "siderlab.kr": ("community", "info_blog_title", "medium", "교육 프랜차이즈 정보 블로그"),
    "startuplus.kr": ("community", "info_blog_title", "medium", "창업 정보 블로그"),
    "fchamall.com": ("platform", "platform_list", "medium", "프랜차이즈 정보 플랫폼(프차몰)"),
    "hi-franchise.com": ("platform", "platform_list", "medium", "프랜차이즈 정보 플랫폼"),
    "bumkok.com": ("community", "info_blog_title", "medium", "정보성 블로그"),
    "ipcjeju.com": ("community", "info_blog_title", "medium", "학원 비교 정보 블로그"),
    "astudy.co.kr": ("community", "info_blog_title", "medium", "교육 정보 블로그"),
    "muuwebsite.com": ("community", "info_blog_title", "medium", "지역 추천 정보 블로그"),
    "thealldream.com": ("community", "info_blog_title", "medium", "추천 정보 블로그"),
    "housingzip365.com": ("community", "info_blog_title", "medium", "부동산 앱 비교 블로그"),
    "maybeconomy.com": ("community", "info_blog_title", "medium", "경제 정보 블로그"),
    "matchgroup.app": ("community", "info_blog_title", "medium", "앱 순위 정보 블로그"),
    "meowth.kr": ("community", "info_blog_title", "medium", "부동산 앱 비교 블로그"),
    "technchip.com": ("community", "info_blog_title", "medium", "앱 추천 정보 블로그"),
    "rollingseed.com": ("community", "info_blog_title", "medium", "추천 정보 블로그"),
    "intlivi.com": ("community", "info_blog_title", "medium", "앱 추천 정보 블로그"),
    "nutri-plus2017.com": ("community", "info_blog_title", "medium", "금융 정보 블로그"),
    "worldinsight20s.tistory.com": ("community", "community_list", "high", "티스토리 블로그"),
    "down.edownl.com": ("community", "info_blog_title", "medium", "앱 설치 안내 블로그"),
    "epost": ("other", "unclassified", "low", ""),
    # 보험 비교·중개 플랫폼
    "ins-compare.co.kr": ("platform", "platform_list", "high", "어린이보험 비교 사이트"),
    "incarinsumall.co.kr": ("platform", "platform_list", "medium", "자동차보험 비교 사이트"),
    "bohumcheck.com": ("platform", "platform_list", "medium", "보험 비교·추천 사이트"),
    "insurankr.com": ("platform", "platform_list", "medium", "암보험 비교 사이트"),
    "medi.koreasafeic.kr": ("platform", "platform_list", "medium", "암보험 비교견적 사이트"),
    "car.finance-information.net": ("platform", "platform_list", "medium", "자동차보험 정보·비교 사이트"),
    "insweb.dothome.co.kr": ("platform", "platform_list", "low", "보험 정보 사이트"),
    "m.cancerok.com": ("platform", "platform_list", "medium", "암보험 정보 사이트"),
    "getcash.kr": ("platform", "platform_list", "medium", "대출 금리 비교 플랫폼"),
    "banksalad.com": ("platform", "platform_list", "high", "뱅크샐러드(금융 비교 플랫폼)"),
    "visualbank.io": ("platform", "platform_list", "medium", "대출 금리 비교 서비스"),
    "report.ziptoss.com": ("platform", "platform_list", "medium", "집토스 리포트(부동산·대출 정보)"),
    "bank-mall.co.kr": ("platform", "platform_list", "high", "뱅크몰(대출 비교 플랫폼)"),
    # 병원·학원·부동산 디렉터리/예약 플랫폼
    "modoodoc.com": ("platform", "platform_list", "high", "모두닥(병원 정보·예약)"),
    "my-doctor.io": ("platform", "platform_list", "high", "마이닥터(병원 정보 플랫폼)"),
    "cashdoc.me": ("platform", "platform_list", "high", "캐시닥(병원 정보 플랫폼)"),
    "goodoc.co.kr": ("platform", "platform_list", "high", "굿닥(병원 예약 플랫폼)"),
    "medinics.kr": ("platform", "platform_list", "high", "메디닉스(병원 정보)"),
    "doctornow.co.kr": ("platform", "platform_list", "high", "닥터나우(병원 정보)"),
    "dentstat.com": ("platform", "platform_list", "high", "덴트스탯(치과 추천·순위 사이트)"),
    "goodhosrank.com": ("platform", "platform_list", "high", "굿호스랭크(병원 순위 사이트)"),
    "dermafinder.kr": ("platform", "platform_list", "high", "더마파인더(피부과 목록)"),
    "dongnedoc.kr": ("platform", "platform_list", "high", "동네닥(병원 정보)"),
    "medicalguide.co.kr": ("platform", "platform_list", "high", "메디컬가이드(병원 추천 정보)"),
    "mediwelfare.net": ("platform", "platform_list", "high", "메디웰페어(병원 비교 정보)"),
    "hanidoc.com": ("platform", "platform_list", "high", "한의사랑 등 한의원 정보 사이트"),
    "local-haniclinic.com": ("platform", "platform_list", "high", "로컬한의원(한의원 목록)"),
    "hospitalprice.kr": ("platform", "platform_list", "high", "병원비 가격 정보 사이트"),
    "clinics.seoul.kr": ("platform", "platform_list", "high", "병원 목록 디렉터리"),
    "medi-spec.com": ("platform", "platform_list", "high", "메디스펙(병원 디렉터리)"),
    "ddocdoc.com": ("platform", "platform_list", "high", "똑닥(병원 예약 플랫폼)"),
    "medieus.com": ("platform", "platform_list", "high", "메디우스(병원 정보 플랫폼)"),
    "yeoshin.co.kr": ("platform", "platform_list", "high", "여신티켓(뷰티·병원 예약 플랫폼)"),
    "hancome.kr": ("platform", "platform_list", "high", "한의원 정보 사이트"),
    "unni.app": ("platform", "platform_list", "high", "언니(병원 상담·예약 플랫폼)"),
    "hospital.abewddd.com": ("platform", "platform_list", "medium", "병원 비교·추천 정보 사이트"),
    "reserve.koreatravelcard.com": ("platform", "platform_list", "medium", "예약 중개 사이트"),
    "waug.com": ("platform", "platform_list", "high", "와우(체험·예약 플랫폼)"),
    "academy.hakwonsin.co.kr": ("platform", "platform_list", "high", "학원신(학원 목록 정보)"),
    "academy.prompie.com": ("platform", "platform_list", "high", "프롬피(학원 목록 정보)"),
    "classup.io": ("platform", "platform_list", "high", "클래스업(학원비 정보 플랫폼)"),
    "learns.academy": ("platform", "platform_list", "high", "학원 정보 플랫폼"),
    "edufindkorea.com": ("platform", "platform_list", "high", "에듀파인드코리아(학원 디렉터리)"),
    "mygongbu.co.kr": ("platform", "platform_list", "high", "마이공부(학원 정보)"),
    "hakwonchangup.com": ("platform", "platform_list", "high", "학원 창업 정보 플랫폼"),
    "apt25.co.kr": ("platform", "platform_list", "high", "아파트25(부동산 중개 목록)"),
    "dokdokplace.kr": ("platform", "platform_list", "high", "부동산 중개업소 목록 플랫폼"),
    "neonet.co.kr": ("platform", "platform_list", "high", "네오넷(부동산 중개 정보)"),
    "m.neonet.co.kr": ("platform", "platform_list", "high", "네오넷(부동산 중개 정보)"),
    "mfund36.neonet.co.kr": ("platform", "platform_list", "high", "네오넷(부동산 중개 정보)"),
    "bp.zigbang.com": ("platform", "platform_list", "high", "직방(부동산 플랫폼)"),
    "pro.dabangapp.com": ("platform", "platform_list", "high", "다방(부동산 플랫폼)"),
    "z-zipanda.com": ("platform", "platform_list", "high", "집판다(부동산 직거래 플랫폼)"),
    "bokduckbbang.com": ("platform", "platform_list", "high", "복덕빵(부동산 직거래 플랫폼)"),
    "about.peterpanz.com": ("platform", "platform_list", "high", "피터팬의 좋은방(부동산 플랫폼)"),
    "soomgo.com": ("platform", "platform_list", "high", "숨고(생활 서비스 중개 플랫폼)"),
    "realtorscan.kr": ("platform", "platform_list", "high", "리얼터스캔(중개사 정보)"),
    "apt2.me": ("platform", "platform_list", "high", "아파트미(부동산 정보)"),
    "home.nemoapp.kr": ("platform", "platform_list", "medium", "부동산 중개 매물 플랫폼"),
    "house.manuz.com": ("platform", "platform_list", "medium", "부동산 실거래가 정보"),
    "hintoffice.com": ("platform", "platform_list", "medium", "사무실 임대 중개"),
    "kmong.com": ("platform", "platform_list", "high", "크몽(프리랜서 중개 플랫폼)"),
    "saramin.co.kr": ("platform", "platform_list", "high", "사람인(기업·구인 정보)"),
    "amazingtalker.co.kr": ("platform", "platform_list", "high", "어메이징토커(과외 중개 플랫폼)"),
    "findsemusa.com": ("platform", "platform_list", "medium", "세무·노무사 찾기 플랫폼"),
    "pandarank.net": ("platform", "platform_list", "low", "순위·추천 정보 사이트"),
    "joonggaetalk.co.kr": ("platform", "platform_list", "medium", "중개톡(부동산 중개 정보)"),
    "tubemap.kr": ("platform", "platform_list", "low", "지역 정보 플랫폼"),
    # 자사 공식 사이트 (보험사·대형 로펌·병원 체인 등)
    "kbinsure.co.kr": ("own", "own_list", "high", "KB손해보험 상품 페이지"),
    "hi.co.kr": ("own", "own_list", "high", "현대해상"),
    "direct.hi.co.kr": ("own", "own_list", "high", "현대해상 다이렉트"),
    "dbinsure.co.kr": ("own", "own_list", "high", "DB손해보험"),
    "cald.insuinfo.co.kr": ("own", "own_list", "high", "DB손해보험 상품 페이지"),
    "toss.im": ("own", "own_list", "high", "토스"),
    "hwawoo.com": ("own", "own_list", "high", "법무법인 화우"),
    "leeko.com": ("own", "own_list", "high", "법무법인 광장"),
    "yulchon.com": ("own", "own_list", "high", "법무법인 율촌"),
    "jipyong.com": ("own", "own_list", "high", "법무법인 지평"),
    "kimnpartners.co.kr": ("own", "own_list", "high", "법무법인 김앤파트너스"),
    "jaseng.co.kr": ("own", "own_list", "high", "자생한방병원"),
    "cheonan.jaseng.co.kr": ("own", "own_list", "high", "자생한방병원 천안점"),
    "cheongju.jaseng.co.kr": ("own", "own_list", "high", "자생한방병원 청주점"),
    "megastudy.net": ("own", "own_list", "high", "메가스터디"),
    "pagodaone.com": ("own", "own_list", "high", "파고다어학원"),
    "pagoda21.com": ("own", "own_list", "high", "파고다어학원"),
    "m.pagoda21.com": ("own", "own_list", "high", "파고다어학원"),
    "wallstreetenglish.co.kr": ("own", "own_list", "high", "월스트리트 잉글리시"),
    "ybmedu.com": ("own", "own_list", "high", "YBM어학원"),
    "ddaksoo.com": ("own", "own_list", "high", "딱풀리는수학(프랜차이즈 본사)"),
    "new.somai.co.kr": ("own", "own_list", "high", "소마사고력수학"),
    "miraeneduplus.co.kr": ("own", "own_list", "high", "미래엔에듀플러스"),
    "askwhy.co.kr": ("own", "own_list", "high", "프랜차이즈 본사 사이트"),
    "creverse.com": ("own", "own_list", "high", "크레버스(청담러닝 등)"),
    "rauction.kr": ("own", "own_list", "medium", "부동산 경매 정보 기업"),
    "xn--z92b21a99fca115gjiveha.org": ("own", "provider_title", "medium", "'청주시교통사고전문변호사' 변호사 홍보 사이트(.org 도메인)"),
    # 중개 플랫폼·커뮤니티 보완
    "lawtalk.co.kr": ("platform", "platform_list", "high", "로톡(변호사 상담 중개 플랫폼)"),
    "safehomes.kr": ("platform", "platform_list", "high", "세이프홈즈(전세·부동산 정보 플랫폼)"),
    "apartsearcher.ai": ("platform", "platform_list", "medium", "아파트 검색 서비스"),
    "gangmom.kr": ("community", "community_list", "medium", "강남맘(맘 커뮤니티)"),
    "brandatlas.co.kr": ("community", "info_blog_title", "medium", "브랜드 정보 사이트"),
    "baram.live": ("community", "info_blog_title", "medium", "AI 추천 비교 블로그"),
    "infomustseenow.com": ("community", "info_blog_title", "medium", "지역 정보 블로그"),
    "jinmedi.com": ("community", "info_blog_title", "medium", "의료 정보 블로그"),
    "sunrisefs.co.kr": ("community", "info_blog_title", "medium", "학원 정보 블로그"),
    "dailyinfo.it.kr": ("community", "info_blog_title", "medium", "정보 공유 블로그"),
    "uni114.co.kr": ("community", "info_blog_title", "medium", "피부과 정보 블로그"),
    # 제공자(법무·노무·의료·학원) 자사 사이트 보완
    "hackers.ac": ("own", "own_list", "high", "해커스 교육"),
    "yunandlee.com": ("own", "provider_title", "medium", "법무법인 윤앤리"),
    "yunandleecrime.com": ("own", "provider_title", "medium", "법무법인 윤앤리(형사)"),
    "lawlibrary.co.kr": ("own", "provider_title", "medium", "법무법인 최선"),
    "ujsdp.com": ("own", "provider_title", "medium", "부동산·명도소송 법무사 사무소"),
    "cn.ujsdp.com": ("own", "provider_title", "medium", "부동산·명도소송 법무사 사무소"),
    "guro-ud.co.kr": ("own", "provider_title", "high", "유디치과 지점"),
    "udc-bg.kr": ("own", "provider_title", "high", "유디치과 지점"),
    "ud-mugeo.kr": ("own", "provider_title", "high", "유디치과 지점"),
}

MEDIA_TLD_EXCLUDE = set()  # 자리 예약

# 커뮤니티·블로그·SNS 플랫폼 호스트
COMMUNITY_HOSTS = {
    "youtube.com", "youtu.be", "instagram.com", "threads.com", "facebook.com", "x.com", "twitter.com",
    "dcinside.com", "m.dcinside.com", "theqoo.net", "clien.net", "paxnet.co.kr", "a-ha.io", "cboard.net",
    "forum.docfriends.com", "brunch.co.kr", "velog.io", "m.cafe.daum.net", "cafe.daum.net",
}
COMMUNITY_SUFFIX = ("tistory.com", "blogspot.com", "velog.io", "brunch.co.kr")
COMMUNITY_PREFIX = ("blog.", "cafe.", "kin.", "m.blog.", "m.cafe.", "m.kin.")

PLATFORM_HOSTS = {
    "map.naver.com", "m.place.naver.com", "place.naver.com", "pay.naver.com", "loan.pay.naver.com",
    "land.naver.com", "n.news.naver.com", "v.daum.net", "news.nate.com", "google.com", "pf.kakao.com", "blog.me", "m.blog.naver.com",
    "apps.apple.com", "play.google.com", "daangn.com", "realty.daangn.com",
    "naver.com", "m.naver.com", "shopping.naver.com", "smartstore.naver.com", "search.naver.com",
    "kakao.com", "map.kakao.com", "place.map.kakao.com",
}

PUBLIC_TLDS = (".go.kr", ".or.kr", ".ac.kr", ".gov", ".mil.kr", ".re.kr", ".edu", ".gouv.fr", ".go.jp", ".lg.jp")
# .org 는 국제 학회·협회가 많아 아래 목록만 공공으로 인정
PUBLIC_ORG_HOSTS = {"kaoms.org", "kperio.org", "koreanmedicine.org", "aafp.org"}

# 정보성(블로그) 신호: 순위·비교·총정리·추천 목록 등. 단독 '추천'은 제공자 사이트 제목에도 흔해 쓰지 않는다.
INFO_RE = re.compile(r"(순위|비교|총정리|후기|어디가|랭킹|체크리스트|모음|꿀팁|BEST\s*\d|TOP\s*\d|TOP\d|\d+곳|\d+개|가이드|정리해|선택\s*기준|고르는\s*법|추천\s*(사이트|top|TOP|best|BEST)|베스트|정보\s*공유|TOP\s*\d+\b|BEST\s*\d+\b)")
# 제공자(의료·법률·노무·교육·중개 기관) 명시 신호
PROVIDER_RE = re.compile(r"(의원|병원|한의원|한방병원|치과|피부과|정형외과|이비인후과|성형외과|클리닉|법무법인|법률사무소|노무법인|변호사|노무사|세무사|회계사|학원|어학원|교습소|공인중개|부동산중개|개업공인중개|학원비|진료|상품안내|원장|전문의|어학|잉글리시|잉글리쉬|수학|과외|상가|분양)")
# 기관명이 제목에 직접 나오면 정보성 제목이어도 자사 사이트로 본다.
INSTITUTION_RE = re.compile(r"(법무법인|법률사무소|노무법인|노무사\s*사무소|한의원|한방병원|의원|병원|클리닉|학원|어학원|교습소|공인중개사\s*사무소)")
APPBUILDER_SUFFIX = (".vercel.app", ".netlify.app", ".pages.dev", ".github.io", ".creatorlink.net", ".oopy.io", ".imweb.me", ".dothome.co.kr")


def classify_domain(host, sample_title=""):
    host = (host or "").lower().strip().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    title = sample_title or ""

    # 1) explicit
    if host in EXPLICIT:
        b, reason, conf, note = EXPLICIT[host]
        return dict(domain=host, bucket=b, reason=reason, confidence=conf, note=note)

    # 2) 공공 TLD
    if host.endswith(PUBLIC_TLDS) and not host.endswith(".org"):
        return dict(domain=host, bucket="public", reason="public_tld", confidence="high", note="")
    if host in PUBLIC_ORG_HOSTS:
        return dict(domain=host, bucket="public", reason="public_list", confidence="high", note="학회·협회 공식 도메인")
    if host.endswith(".org") and host not in ("en.wikipedia.org",):
        return dict(domain=host, bucket="public", reason="public_tld", confidence="high", note="비영리·학회 도메인(.org)")

    # 3) 커뮤니티/블로그
    if host in COMMUNITY_HOSTS or host.endswith(COMMUNITY_SUFFIX) or host.startswith(COMMUNITY_PREFIX):
        return dict(domain=host, bucket="community", reason="community_prefix" if host.startswith(COMMUNITY_PREFIX) else "community_list", confidence="high", note="")
    if ".blog." in host or host.startswith("blog.") or host.startswith("cafe.") or host.startswith("m.blog.") or host.startswith("m.cafe."):
        return dict(domain=host, bucket="community", reason="community_prefix", confidence="high", note="")
    if host.endswith(".blogspot.com") or host.endswith(".tistory.com"):
        return dict(domain=host, bucket="community", reason="community_list", confidence="high", note="")

    # 4) 플랫폼
    if host in PLATFORM_HOSTS or host.endswith(".naver.com") or host.endswith(".daum.net") or host.endswith(".kakao.com"):
        return dict(domain=host, bucket="platform", reason="platform_list", confidence="high", note="포털·플랫폼 서비스")
    if host.endswith(APPBUILDER_SUFFIX):
        if title and PROVIDER_RE.search(title) and not INFO_RE.search(title):
            return dict(domain=host, bucket="own", reason="provider_title", confidence="medium", note="")
        return dict(domain=host, bucket="community", reason="info_blog_title", confidence="low", note="개인·소규모 사이트(빌더 호스팅)")

    # 5) 제목 휴리스틱: 기관명이 제목에 있으면 자사, 정보성 제목이면 블로그, 제공자 신호면 자사
    if title:
        if INFO_RE.search(title) and not (INSTITUTION_RE.search(title) and not re.search(r"순위|비교|총정리|\d+곳|\d+개|어디가|랭킹|BEST\s*\d|TOP\s*\d", title)):
            return dict(domain=host, bucket="community", reason="info_blog_title", confidence="medium", note="")
        if PROVIDER_RE.search(title):
            return dict(domain=host, bucket="own", reason="provider_title", confidence="medium", note="")

    # 6) 기본값
    if host.endswith((".co.kr", ".kr", ".com", ".net", ".me", ".shop", ".store", ".app", ".legal", ".healthcare", ".jp", ".io", ".cc", ".im")):
        return dict(domain=host, bucket="own", reason="business_default", confidence="low", note="")
    return dict(domain=host, bucket="other", reason="unclassified", confidence="low", note="")


def collect_domains(snapshot):
    """스냅샷의 질문별 인용(응답 단위)과 카테고리 citations(도메인 단위)에서 도메인별 표본 제목 수집."""
    info = {}

    def touch(domain):
        return info.setdefault(domain, {"count": 0, "titles": [], "genrank_types": []})

    def add(d, title=None, gtype=None, n=1):
        if not d:
            return
        e = touch(d)
        e["count"] += n
        if title and title not in e["titles"] and len(e["titles"]) < 4:
            e["titles"].append(title)
        if gtype and gtype not in e["genrank_types"]:
            e["genrank_types"].append(gtype)

    for cat in snapshot.get("categories", {}).values():
        for r in (cat.get("question_results") or {}).values():
            for resp in r.get("responses", []):
                for c in resp.get("citations") or []:
                    add(c.get("domain"), c.get("title"), c.get("type"))
        cit = cat.get("citations") or {}
        for dm in cit.get("domains") or []:
            add(dm.get("domain"), (dm.get("urls") or [{}])[0].get("title"), dm.get("type"), n=0)
    for reg in snapshot.get("regional", {}).values():
        for r in (reg.get("question_results") or {}).values():
            for resp in r.get("responses", []):
                for c in resp.get("citations") or []:
                    add(c.get("domain"), c.get("title"), c.get("type"))
    return info


def build(snapshot=None, out_path=None):
    if snapshot is None:
        snapshot = json.load(open(os.path.join(ROOT, "data", "snapshot.json"), encoding="utf-8"))
    info = collect_domains(snapshot)
    result = {}
    for host, meta in sorted(info.items(), key=lambda kv: -kv[1]["count"]):
        sample_title = meta["titles"][0] if meta["titles"] else ""
        rec = classify_domain(host, sample_title)
        rec["sample_title"] = sample_title[:120]
        rec["genrank_types"] = meta["genrank_types"]
        rec["citation_count"] = meta["count"]
        result[host] = rec
    out = {"buckets": BUCKETS, "bucket_order": BUCKET_ORDER, "reasons": REASONS, "domains": result}
    out_path = out_path or os.path.join(ROOT, "data", "classification.json")
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    out = build()
    from collections import Counter
    c = Counter(v["bucket"] for v in out["domains"].values())
    vol = Counter()
    for v in out["domains"].values():
        vol[v["bucket"]] += max(v["citation_count"], 0)
    print("domains:", len(out["domains"]))
    for b in BUCKET_ORDER:
        print(f"  {b:10s} domains={c[b]:4d}  citation_volume={vol[b]}")
    # 검수용: 낮은 신뢰도 샘플
    low = [v for v in out["domains"].values() if v["confidence"] == "low"]
    print("low confidence:", len(low))
    for v in low[:60]:
        print("   ", v["domain"], "→", v["bucket"], "|", v["sample_title"][:50])

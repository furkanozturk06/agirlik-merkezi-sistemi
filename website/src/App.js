import { useState, useEffect } from 'react';

// İKONLAR
import { Users, FileText, TrendingUp, Download, Link, Play, Scale, Camera, Cpu, Code, Activity, Settings, Layers, Monitor } from 'lucide-react';

import './index.css';
import mainManuImage from './images/main_manu3.jpg';

import prototipImg from './images/prototip.png';
import arayuzImg from './images/arayuz.png';
import sideRightImg from './images/side_right.png';
import sideLeftImg from './images/side_left.png';

// --- Sabit Veriler ---
const projectData = {
    groupName: "Ağırlık Merkezi Sistemi",
    tagline: "Hava Aracı Ağırlık Merkezi Hesaplama ve Otomatik Dengeleme Sistemi",
    program: "Proje",
    members: [
        { name: "Furkan Öztürk", role: "Yazılım Mühendisi" },
    ],

    stakeholders: {
        consultant: { name: "Doç.Dr.Hakan Gündüz", role: "Danışman Hoca" },
    },
};


// --- Bileşenler ---

// 1. Ana Sayfa (HeroSection)
const HeroSection = () => {
    const [isVideoVisible, setIsVideoVisible] = useState(false);

    const handleToggleVideo = () => {
        setIsVideoVisible(!isVideoVisible);
    };

    return (
        <div id="anasayfa" className="relative h-[90vh] flex flex-col items-center justify-center text-white overflow-hidden bg-cover bg-center" style={{ backgroundImage: `url(${mainManuImage})` }}>
            <div className="absolute inset-0 bg-gradient-to-br from-indigo-900/80 to-blue-900/80 opacity-90"></div>
            
            <div className="relative z-10 text-center px-4 md:px-8 max-w-4xl mx-auto">
                <h1 className="text-5xl md:text-7xl font-extrabold mb-4 tracking-tight">{projectData.groupName}</h1>
                <p className="text-xl md:text-3xl font-light mb-6 text-white">{projectData.tagline}</p>
                <span className="inline-block px-4 py-2 bg-yellow-500 text-gray-900 font-bold rounded-full shadow-lg">{projectData.program} Projesi</span>

                <div 
                    className={`mt-10 max-w-full mx-auto transition-all duration-500 ease-in-out transform ${isVideoVisible ? 'opacity-100 scale-100 h-auto' : 'opacity-0 scale-95 h-0 pointer-events-none'}`}
                    style={{ height: isVideoVisible ? '50vh' : '0', overflow: 'hidden' }}
                >
                    <div className="relative w-full h-full bg-black rounded-xl shadow-2xl border-4 border-white/30">
                        <iframe
                            title="Aircraft Center of Gravity Explained"
                            className="absolute top-0 left-0 w-full h-full rounded-xl"
                            src={projectData.videoUrl}
                            frameBorder="0"
                            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                            allowFullScreen
                        ></iframe>
                    </div>
                </div>
            </div>

            <button onClick={handleToggleVideo} className="fixed bottom-8 left-8 z-50 inline-flex items-center space-x-3 px-6 py-3 bg-pink-900 text-white font-bold rounded-full shadow-xl hover:bg-pink-700 transition duration-300 transform hover:scale-105 animate-bounce">
                <Play className="w-6 h-6" />
                <span>{isVideoVisible ? 'Eğitici Videoyu Kapat' : 'Konuyla İlgili Eğitici Videoyu İzle'}</span>
            </button>
        </div>
    );
};



// 3. Proje Açıklaması (Görseller tam kenara yaslı)
const DescriptionSection = () => (
    <section id="aciklama" className="bg-gray-50">
        {/* w-full: Tam genişlik, flex-row: Yan yana dizilim */}
        <div className="w-full flex flex-col lg:flex-row items-stretch">
            
            {/* SOL GÖRSEL - Tam kenara yapışık */}
            <div className="hidden lg:block lg:w-1/5">
                <img 
                    src={sideLeftImg} 
                    alt="Left" 
                    className="w-full h-full object-cover" 
                />
            </div>

            {/* ORTA METİN ALANI - Okunabilirlik için kısıtlı genişlik */}
            <div className="lg:w-3/5 py-16 px-4 md:px-12 flex flex-col justify-center">
                <div className="max-w-4xl mx-auto">
                    <div className="text-center mb-12">
                        <h2 className="text-4xl font-bold text-gray-800 flex items-center justify-center gap-3">
                            Proje Detayı: Ağırlık Merkezi (AGM) Kontrolü
                        </h2>
                        <div className="w-24 h-1.5 bg-indigo-600 rounded-full mx-auto mt-5"></div>
                    </div>

                    <p className="text-lg text-gray-700 mb-10 leading-relaxed text-center px-4">
                        Hava araçlarının tasarımında kritik bir parametre olan Ağırlık Merkezi (AGM), uçuş emniyetini, aerodinamik performansı ve yakıt verimliliğini doğrudan belirler. <span className="text-indigo-600 font-bold">Ağırlık Merkezi Sistemi</span> projesinin bu aşamasında, üç adet loadcell ile ağırlık merkezini <span className="font-semibold text-gray-800">anlık olarak ölçen ve gerçek zamanlı görselleştiren</span> bir sistem geliştirilmiştir. Sapmaları fiziksel olarak sıfırlayan otonom dengeleme mekanizması (step motor + karşı ağırlık) ise <span className="font-semibold text-gray-800">tasarım aşamasında olup henüz donanımsal olarak uygulanmamıştır</span>. Bu, havacılıkta operasyonel güvenilirliği artırmayı amaçlayan yenilikçi bir yaklaşımdır.
                    </p>

                    <div className="grid md:grid-cols-2 gap-10">
                        <div className="p-8 bg-white rounded-xl shadow-xl transition duration-300 hover:shadow-2xl border-t-4 border-blue-500">
                            <TrendingUp className="text-blue-500 w-10 h-10 mb-4" />
                            <h3 className="text-2xl font-bold text-gray-800 mb-3">Yüksek Hassasiyetli AGM Hesaplama</h3>
                            <p className="text-gray-600 leading-relaxed">
                                Hava aracı yerdeyken, her bir iniş takımı altına konumlandırılan <span className="font-semibold text-gray-800">üç (3) adet yüksek hassasiyetli loadcell</span> aracılığıyla ağırlık verileri anlık olarak toplanır.
                            </p>
                        </div>

                        <div className="p-8 bg-white rounded-xl shadow-xl transition duration-300 hover:shadow-2xl border-t-4 border-blue-500">
                            <Scale className="text-blue-500 w-10 h-10 mb-4" />
                            <h3 className="text-2xl font-bold text-gray-800 mb-3">Otonom Dengeleme (Planlanan Aşama)</h3>
                            <p className="text-gray-600 mb-4 leading-relaxed">
                                Sonraki aşamada dengelemenin, hava aracının boylamasına ve enlemesine düzlemlerde hareket edebilen, <span className="font-semibold text-green-700">step motorlar ile kontrol edilen akıllı bir karşı ağırlık sistemi</span> kullanılarak gerçekleştirilmesi tasarlanmaktadır. Bu mekanizma <span className="font-semibold text-gray-800">henüz donanımsal olarak kurulmamıştır</span>; mevcut sistem ölçüm ve görselleştirme yapar.
                            </p>
                        </div>
                    </div>
                </div>
            </div>

            {/* SAĞ GÖRSEL - Tam kenara yapışık */}
            <div className="hidden lg:block lg:w-1/5">
                <img 
                    src={sideRightImg} 
                    alt="Right" 
                    className="w-full h-full object-cover" 
                />
            </div>
        </div>
    </section>
);

// 4. Kullanılan Teknolojiler (Tech Stack) Şeridi - RENGİ GÜNCELLENDİ
const TechStackSection = () => (
    <section className="py-12 bg-indigo-950 text-white">
        <div className="max-w-6xl mx-auto px-4 text-center">
            <h3 className="text-2xl font-bold mb-8 text-indigo-200 tracking-wide uppercase text-sm">Projede Kullanılan Temel Teknolojiler</h3>
            
            <div className="flex flex-wrap justify-center gap-4 md:gap-6">
                <div className="flex items-center gap-2 bg-indigo-900 px-5 py-3 rounded-full shadow-lg border border-indigo-800 hover:bg-indigo-800 transition cursor-default">
                    <Cpu className="text-blue-400 w-5 h-5" /> <span className="font-medium">C/C++ & Gömülü Sistemler</span>
                </div>
                <div className="flex items-center gap-2 bg-indigo-900 px-5 py-3 rounded-full shadow-lg border border-indigo-800 hover:bg-indigo-800 transition cursor-default">
                    <Monitor className="text-cyan-400 w-5 h-5" /> <span className="font-medium">Python (Arayüz / UI)</span>
                </div>
                <div className="flex items-center gap-2 bg-indigo-900 px-5 py-3 rounded-full shadow-lg border border-indigo-800 hover:bg-indigo-800 transition cursor-default">
                    <Code className="text-pink-400 w-5 h-5" /> <span className="font-medium">React.js & Web</span>
                </div>
                <div className="flex items-center gap-2 bg-indigo-900 px-5 py-3 rounded-full shadow-lg border border-indigo-800 hover:bg-indigo-800 transition cursor-default">
                    <Activity className="text-green-400 w-5 h-5" /> <span className="font-medium">Loadcell & Sensör Ağları</span>
                </div>
                <div className="flex items-center gap-2 bg-indigo-900 px-5 py-3 rounded-full shadow-lg border border-indigo-800 hover:bg-indigo-800 transition cursor-default">
                    <Settings className="text-yellow-400 w-5 h-5" /> <span className="font-medium">Step Motor Kontrolü (Planlanan)</span>
                </div>
                <div className="flex items-center gap-2 bg-indigo-900 px-5 py-3 rounded-full shadow-lg border border-indigo-800 hover:bg-indigo-800 transition cursor-default">
                    <Layers className="text-purple-400 w-5 h-5" /> <span className="font-medium">3D Modelleme & Baskı</span>
                </div>
            </div>
        </div>
    </section>
);


// 5. Proje Galerisi
const GallerySection = () => (
    <section id="galeri" className="py-16 px-4 md:px-12 bg-white">
        <div className="max-w-7xl mx-auto">
            <div className="text-center mb-12">
                <h2 className="text-4xl font-bold text-gray-800 flex items-center justify-center gap-3">
                    <Camera className="text-indigo-600 w-10 h-10" /> Proje Galerisi
                </h2>
                <div className="w-24 h-1.5 bg-indigo-600 rounded-full mx-auto mt-5"></div>
            </div>
            
            <div className="grid lg:grid-cols-3 gap-8">
                <div className="bg-gray-50 rounded-2xl overflow-hidden shadow-lg hover:shadow-2xl transition duration-300 border border-gray-200 flex flex-col group">
                    <div className="h-64 overflow-hidden bg-black flex items-center justify-center">
                        <img src={prototipImg} alt="Sistem Prototipi" className="w-full h-full object-cover transform group-hover:scale-105 transition duration-500" />
                    </div>
                    <div className="p-6 flex-grow flex flex-col justify-between">
                        <div>
                            <h3 className="text-xl font-bold text-gray-800 mb-3 border-b border-gray-200 pb-2">Sistem Prototipi</h3>
                            <p className="text-gray-600 text-sm leading-relaxed">
                                Özel olarak tasarladığımız tandem rotorlu helikopter modelimiz. Bu prototip, sensörlerle ölçülen ağırlık verilerine göre ağırlık merkezini belirler. Otonom dengeleme sağlayan step motorlar, vidalı mil ve hareketli karşı kütle mekanizması ise tasarım aşamasında olup henüz donanımsal olarak eklenmemiştir.
                            </p>
                        </div>
                    </div>
                </div>

                <div className="bg-gray-50 rounded-2xl overflow-hidden shadow-lg hover:shadow-2xl transition duration-300 border border-gray-200 flex flex-col group">
                    <div className="h-64 overflow-hidden bg-[#0d131f] flex items-center justify-center border-b border-gray-200">
                        <img src={arayuzImg} alt="Kullanıcı Arayüzü" className="w-full h-full object-contain transform group-hover:scale-105 transition duration-500 p-2" />
                    </div>
                    <div className="p-6 flex-grow flex flex-col justify-between">
                        <div>
                            <h3 className="text-xl font-bold text-gray-800 mb-3 border-b border-gray-200 pb-2">Kullanıcı Arayüzü (UI)</h3>
                            <p className="text-gray-600 text-sm leading-relaxed">
                                Geliştirdiğimiz kontrol paneli arayüzü. Bu panel üzerinden, hava aracının ağırlık merkezi koordinatları, optimum noktadan milimetrik sapma miktarı ve denge/sapma durumu canlı olarak takip edilebilmektedir. Panel, ölçüm ve görselleştirmeye odaklıdır; fiziksel dengeleme aktüatörleri henüz bulunmamaktadır.
                            </p>
                        </div>
                    </div>
                </div>

            </div>
        </div>
    </section>
);


// 6. Grup Üyeleri
const TeamSection = () => (
    <section id="ekip" className="py-16 px-4 md:px-12 bg-gray-900 text-white">
        <div className="max-w-6xl mx-auto">
            <div className="text-center mb-12">
                <h2 className="text-4xl font-bold text-white flex items-center justify-center gap-3">
                    <Users className="text-blue-500 w-10 h-10" /> Grup Üyeleri
                </h2>
                <div className="w-24 h-1.5 bg-blue-500 rounded-full mx-auto mt-5"></div>
            </div>

            <div className="grid md:grid-cols-4 gap-8">
                {projectData.members.map((member, index) => (
                    <div key={index} className="text-center p-6 bg-gray-800 rounded-xl shadow-lg border-t-4 border-indigo-600 transform hover:scale-[1.03] transition duration-300">
                        <div className="w-20 h-20 bg-blue-500/20 rounded-full mx-auto mb-4 flex items-center justify-center text-xl font-bold border-2 border-blue-500">
                            {member.name.split(' ')[0][0]}{member.name.split(' ').slice(-1)[0][0]}
                        </div>
                        <h3 className="text-xl font-semibold text-white">{member.name}</h3>
                        <p className="text-sm text-blue-300 mt-1">{member.role}</p>
                    </div>
                ))}
            </div>
        </div>
    </section>
);


// 7. Paydaşlar ve İletişim Bilgileri
const StakeholderSection = () => (
    <section id="paydaslar" className="py-16 px-4 md:px-12 bg-white">
        <div className="max-w-6xl mx-auto">
            <div className="text-center mb-12">
                <h2 className="text-4xl font-bold text-gray-800 flex items-center justify-center gap-3">
                    <Link className="text-indigo-600 w-10 h-10" /> Paydaşlar ve Yönetim
                </h2>
                <div className="w-24 h-1.5 bg-indigo-600 rounded-full mx-auto mt-5"></div>
            </div>
            
            <div className="grid md:grid-cols-2 gap-8 mb-12">
                <div className="p-6 bg-indigo-50 rounded-xl shadow-lg border-l-4 border-indigo-600">
                    <h3 className="text-2xl font-semibold text-gray-800 mb-3">{projectData.stakeholders.coordinator.role}</h3>
                    <p className="text-xl font-bold text-indigo-700">{projectData.stakeholders.coordinator.name}</p>
                    <p className="text-sm text-gray-500 mt-2">Teknik süreçlerin takibi ve proje yönetim desteği.</p>
                </div>
                
                <div className="p-6 bg-blue-50 rounded-xl shadow-lg border-l-4 border-blue-600">
                    <h3 className="text-2xl font-semibold text-gray-800 mb-3">{projectData.stakeholders.consultant.role}</h3>
                    <p className="text-xl font-bold text-blue-700">{projectData.stakeholders.consultant.name}</p>
                    <p className="text-sm text-gray-500 mt-2">Akademik rehberlik ve metodolojik danışmanlık.</p>
                </div>
            </div>

            <div className="text-center mb-8 mt-16">
                <h3 className="text-3xl font-bold text-gray-800">Jüri Üyeleri</h3>
                <div className="w-16 h-1 bg-gray-300 rounded-full mx-auto mt-4"></div>
            </div>

            <div className="flex justify-center gap-8 flex-wrap">
                {projectData.stakeholders.jury.map((member, index) => (
                    <div key={index} className="w-full sm:w-60 p-5 bg-gray-100 rounded-lg shadow-md text-center transform hover:scale-[1.02] transition duration-200">
                        <h4 className="text-lg font-semibold text-gray-800">{member.name}</h4>
                        <p className="text-sm text-yellow-600 mt-1">{member.role}</p>
                    </div>
                ))}
            </div>
        </div>
    </section>
);


// 8. Raporlar Sistemi
const ReportSection = () => {
    return (
        <section id="raporlar" className="py-16 px-4 md:px-12 bg-gray-50">
            <div className="max-w-6xl mx-auto">
                <div className="text-center mb-12">
                    <h2 className="text-4xl font-bold text-gray-800 flex items-center justify-center gap-3">
                        <FileText className="text-indigo-600 w-10 h-10" /> Proje Belgeleri
                    </h2>
                    <div className="w-24 h-1.5 bg-indigo-600 rounded-full mx-auto mt-5"></div>
                </div>
                
                <p className="text-center text-gray-600 mb-8">
                    Proje süreci boyunca hazırlanan teknik raporları ve belgeleri aşağıda bulabilirsiniz.
                </p>

                <div className="space-y-4 max-w-3xl mx-auto">
                    {projectData.mockReports.map((report) => (
                        <div 
                            key={report.id} 
                            className="flex justify-between items-center p-4 bg-white rounded-lg shadow-md hover:shadow-xl transition duration-300 border-l-4 border-blue-500"
                        >
                            <div>
                                <h4 className="text-lg font-medium text-gray-900">{report.title}</h4>
                                <p className="text-sm text-gray-500 mt-1">Yayın Tarihi: {report.date}</p>
                            </div>
                            
                            {report.filePath ? (
                                <a
                                    href={report.filePath} 
                                    download 
                                    target="_blank" 
                                    rel="noopener noreferrer" 
                                    className="flex items-center space-x-2 px-4 py-2 bg-green-500 text-white font-semibold rounded-full shadow-md hover:bg-green-600 transition duration-300"
                                    aria-label={`${report.title} dosyasını indir`}
                                >
                                    <Download className="w-5 h-5" />
                                    <span>İndir</span>
                                </a>
                            ) : (
                                <span
                                    className="flex items-center space-x-2 px-4 py-2 bg-gray-400 text-white font-semibold rounded-full shadow-md cursor-not-allowed"
                                >
                                    <span>Yakında</span>
                                </span>
                            )}
                        </div>
                    ))}
                </div>
            </div>
        </section>
    );
};


// 9. Navigasyon Çubuğu
const Navbar = () => {
    const [isScrolled, setIsScrolled] = useState(false);

    useEffect(() => {
        const handleScroll = () => {
            setIsScrolled(window.scrollY > 50);
        };
        window.addEventListener('scroll', handleScroll);
        return () => window.removeEventListener('scroll', handleScroll);
    }, []);

    const navItems = [
        { name: "Ana Sayfa", href: "#anasayfa" },
        { name: "Açıklama", href: "#aciklama" },
        { name: "Galeri", href: "#galeri" },
        { name: "Ekip", href: "#ekip" },
        { name: "Paydaşlar", href: "#paydaslar" }, 
        { name: "Raporlar", href: "#raporlar" },
    ];

    return (
        <header className={`sticky top-0 z-50 transition duration-300 ${isScrolled ? 'bg-gray-900/95 shadow-2xl backdrop-blur-sm' : 'bg-transparent'}`}>
            <nav className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
                <div className="text-2xl font-bold text-white tracking-wider">
                    {projectData.groupName}
                </div>
                <div className="flex space-x-6">
                    {navItems.map((item) => (
                        <a 
                            key={item.name}
                            href={item.href} 
                            className="text-white hover:text-blue-400 transition duration-150 font-medium text-lg"
                        >
                            {item.name}
                        </a>
                    ))}
                </div>
            </nav>
        </header>
    );
};


// --- Ana Uygulama Bileşeni ---
const App = () => {
    
    return (
        <div className="font-sans antialiased bg-white min-h-screen">
            
            <style>
                {`
                @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@500;700;800&family=Lato:wght@400;700&display=swap');
                
                html { scroll-behavior: smooth; }
                
                body { 
                    font-family: 'Lato', sans-serif; 
                }
                
                h1, h2, h3, h4, h5, h6 { 
                    font-family: 'Montserrat', sans-serif; 
                }
                
                @keyframes bounce {
                    0%, 100% { transform: translateY(-25%); animation-timing-function: cubic-bezier(0.8, 0, 1, 1); }
                    50% { transform: translateY(0); animation-timing-function: cubic-bezier(0, 0, 0.2, 1); }
                }
                .animate-bounce { animation: bounce 1s infinite; }
                `}
            </style>
            
            <Navbar />
            <main>
                <HeroSection />
                <DescriptionSection />
                <TechStackSection />
                <GallerySection />
                <TeamSection />
                <StakeholderSection /> 
                <ReportSection />
            </main>
            
            {/* Footer */}
            <footer className="bg-gray-800 text-white py-6 text-center border-t border-blue-700 flex flex-col items-center justify-center">
                <div className="max-w-6xl mx-auto text-sm mb-2">
                    © {new Date().getFullYear()} {projectData.groupName} | {projectData.program} Projesi
                </div>
                <div className="text-xs text-gray-400 font-light tracking-wide">
                    Created by Furkan Öztürk
                </div>
            </footer>
        </div>
    );
};

export default App;
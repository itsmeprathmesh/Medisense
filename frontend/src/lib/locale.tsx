"use client";

import { createContext, useContext, useEffect, useMemo, useState } from "react";

export type Locale = "en" | "hi" | "mr";
type Messages = Record<string, string>;

const messages: Record<Locale, Messages> = {
  en: {
    overview: "Overview", symptoms: "Symptom checker", records: "Health records", prescription: "Prescription reader",
    reminders: "Medicine reminders", doctors: "Find doctors", sos: "Family SOS", prototype: "Research prototype",
    emergency: "Immediate danger", callEmergency: "Call emergency services directly",
    sosLimit: "Family SOS is not an emergency dispatch service. Do not wait for a contact or message if someone may be in immediate danger.",
    direct112: "In India, call 112 for emergency assistance.", language: "Display language", untranslated: "Some feature details remain in English.",
    navigation: "Primary navigation", disclaimer: "For research and demonstration only.", disclaimerText: "This prototype does not diagnose conditions, prescribe treatment, or replace advice from a qualified healthcare professional. If you may be experiencing an emergency, contact local emergency services directly.",
    safetyAlerts: "Safety alerts", reports: "Assessment reports", settings: "Settings", settingsTitle: "Display and data settings", settingsIntro: "Choose the language for shared navigation and the emergency guidance currently translated in this prototype.", localDataTitle: "Local prototype data", localDataText: "This app has no sign-in or separate user accounts. Saved assessments, uploaded records, reminders, and trusted contacts are stored locally without per-user access controls. Use synthetic data only.", recordsLink: "Open local health records",
  },
  hi: {
    overview: "मुख्य पृष्ठ", symptoms: "लक्षण जाँच", records: "स्वास्थ्य रिकॉर्ड", prescription: "पर्चे का पाठ",
    reminders: "दवा रिमाइंडर", doctors: "डॉक्टर खोजें", sos: "परिवार SOS", prototype: "अनुसंधान प्रोटोटाइप",
    emergency: "आपातकालीन मार्गदर्शन", callEmergency: "आपातकालीन निर्देश (अंग्रेज़ी)",
    sosLimit: "इस आपातकालीन संदेश की समीक्षा की हुई हिंदी उपलब्ध नहीं है। नीचे दिया गया निर्देश अंग्रेज़ी में है। Family SOS आपातकालीन सेवा नहीं है; तत्काल खतरे में संदेश की प्रतीक्षा न करें।",
    direct112: "In India, call 112 for emergency assistance.", language: "प्रदर्शन भाषा", untranslated: "कुछ सुविधा विवरण अभी अंग्रेज़ी में हैं।",
    navigation: "मुख्य नेविगेशन", disclaimer: "केवल अनुसंधान और प्रदर्शन के लिए।", disclaimerText: "यह प्रोटोटाइप रोग का निदान या उपचार निर्धारित नहीं करता और योग्य स्वास्थ्य पेशेवर की सलाह का विकल्प नहीं है। आपातकाल हो सकता है तो सीधे स्थानीय आपातकालीन सेवाओं से संपर्क करें।",
    englishFallbackNotice: "इस सुविधा के फ़ॉर्म, परिणाम और सहायता पाठ अंग्रेज़ी में हैं। विशेषज्ञ-समीक्षित अनुवाद उपलब्ध नहीं होने पर आपातकालीन निर्देश अंग्रेज़ी में दिखाए जाते हैं।",
    safetyAlerts: "सुरक्षा चेतावनियाँ", reports: "मूल्यांकन रिपोर्ट", settings: "सेटिंग्स", settingsTitle: "भाषा और डेटा सेटिंग्स", settingsIntro: "इस प्रोटोटाइप में अभी अनुवादित साझा नेविगेशन और आपातकालीन मार्गदर्शन की भाषा चुनें।", localDataTitle: "स्थानीय प्रोटोटाइप डेटा", localDataText: "इस ऐप में साइन-इन या अलग-अलग उपयोगकर्ता खाते नहीं हैं। सहेजे गए मूल्यांकन, रिकॉर्ड, रिमाइंडर और विश्वसनीय संपर्क बिना प्रति-उपयोगकर्ता पहुँच नियंत्रण के स्थानीय रूप से रखे जाते हैं। केवल कृत्रिम डेटा का उपयोग करें।", recordsLink: "स्थानीय स्वास्थ्य रिकॉर्ड खोलें",
  },
  mr: {
    overview: "मुख्य पृष्ठ", symptoms: "लक्षण तपासणी", records: "आरोग्य नोंदी", prescription: "प्रिस्क्रिप्शन मजकूर",
    reminders: "औषध स्मरणपत्रे", doctors: "डॉक्टर शोधा", sos: "कुटुंब SOS", prototype: "संशोधन प्रोटोटाइप",
    emergency: "आपत्कालीन मार्गदर्शन", callEmergency: "आपत्कालीन सूचना (इंग्रजी)",
    sosLimit: "या आपत्कालीन संदेशाचे पुनरावलोकन केलेले मराठी भाषांतर उपलब्ध नाही. खालील सूचना इंग्रजीत आहे. Family SOS ही आपत्कालीन सेवा नाही; तातडीच्या धोक्यात संदेशाची वाट पाहू नका.",
    direct112: "In India, call 112 for emergency assistance.", language: "प्रदर्शन भाषा", untranslated: "काही सुविधा तपशील अद्याप इंग्रजीत आहेत.",
    navigation: "मुख्य नेव्हिगेशन", disclaimer: "फक्त संशोधन आणि प्रात्यक्षिकासाठी.", disclaimerText: "हा प्रोटोटाइप निदान किंवा उपचार देत नाही आणि पात्र आरोग्यतज्ज्ञांच्या सल्ल्याचा पर्याय नाही. आपत्कालीन परिस्थिती असू शकते तर थेट स्थानिक आपत्कालीन सेवांशी संपर्क साधा.",
    englishFallbackNotice: "या सुविधेचे फॉर्म, परिणाम आणि मदत मजकूर इंग्रजीत आहेत. तज्ज्ञांनी पुनरावलोकन केलेले भाषांतर उपलब्ध नसल्यास आपत्कालीन सूचना इंग्रजीत दाखवल्या जातात.",
    safetyAlerts: "सुरक्षा सूचना", reports: "मूल्यांकन अहवाल", settings: "सेटिंग्ज", settingsTitle: "भाषा आणि डेटा सेटिंग्ज", settingsIntro: "या प्रोटोटाइपमध्ये सध्या अनुवादित असलेल्या सामायिक नेव्हिगेशन आणि आपत्कालीन मार्गदर्शनाची भाषा निवडा.", localDataTitle: "स्थानिक प्रोटोटाइप डेटा", localDataText: "या अॅपमध्ये साइन-इन किंवा स्वतंत्र वापरकर्ता खाती नाहीत. जतन केलेले मूल्यांकन, नोंदी, स्मरणपत्रे आणि विश्वासू संपर्क प्रति-वापरकर्ता प्रवेश नियंत्रणाशिवाय स्थानिकरित्या ठेवले जातात. फक्त कृत्रिम डेटा वापरा.", recordsLink: "स्थानिक आरोग्य नोंदी उघडा",
  },
};

const LocaleContext = createContext<{ locale: Locale; setLocale: (locale: Locale) => void }>({ locale: "en", setLocale: () => undefined });

export function LocaleProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>("en");
  useEffect(() => { document.documentElement.lang = locale; }, [locale]);
  const value = useMemo(() => ({ locale, setLocale: setLocaleState }), [locale]);
  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocale() {
  const context = useContext(LocaleContext);
  return { ...context, t: (key: string) => messages[context.locale][key] ?? messages.en[key] ?? key };
}

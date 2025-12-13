#!/usr/bin/env python3
"""
Script per analizzare tutte le conversations associate alle properties in Firestore
e generare un report sul comportamento dell'AI.
"""

import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from google.cloud import firestore
from google.oauth2 import service_account


class ConversationAnalyzer:
    """Analizza le conversations da Firestore."""

    def __init__(self):
        """Inizializza il client Firestore."""
        # Prova diverse opzioni per le credenziali
        credentials = None
        
        # 1. Prova FIREBASE_CREDENTIALS_PATH
        creds_path = os.environ.get("FIREBASE_CREDENTIALS_PATH")
        if creds_path and Path(creds_path).exists():
            print(f"🔑 Usando credenziali da: {creds_path}")
            credentials = service_account.Credentials.from_service_account_file(creds_path)
        
        # 2. Prova GOOGLE_APPLICATION_CREDENTIALS
        elif "GOOGLE_APPLICATION_CREDENTIALS" in os.environ:
            creds_path = os.environ["GOOGLE_APPLICATION_CREDENTIALS"]
            if Path(creds_path).exists():
                print(f"🔑 Usando credenziali da: {creds_path}")
                credentials = service_account.Credentials.from_service_account_file(creds_path)
        
        # 3. Prova FIREBASE_CREDENTIALS_JSON
        elif "FIREBASE_CREDENTIALS_JSON" in os.environ:
            print("🔑 Usando credenziali da FIREBASE_CREDENTIALS_JSON")
            creds_json = os.environ["FIREBASE_CREDENTIALS_JSON"]
            if isinstance(creds_json, str):
                creds_dict = json.loads(creds_json)
            else:
                creds_dict = creds_json
            credentials = service_account.Credentials.from_service_account_info(creds_dict)
        
        if credentials:
            self.client = firestore.Client(credentials=credentials)
        else:
            # Fallback a Application Default Credentials
            print("🔑 Tentativo di usare Application Default Credentials...")
            try:
                self.client = firestore.Client()
            except Exception as e:
                print(f"❌ Impossibile inizializzare Firestore client: {e}", file=sys.stderr)
                print("", file=sys.stderr)
                print("💡 Configura una delle seguenti opzioni:", file=sys.stderr)
                print("   - FIREBASE_CREDENTIALS_PATH=/path/to/credentials.json", file=sys.stderr)
                print("   - GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json", file=sys.stderr)
                print("   - FIREBASE_CREDENTIALS_JSON='{...}' (JSON string)", file=sys.stderr)
                sys.exit(1)
        self.stats = {
            "total_properties": 0,
            "properties_with_conversations": 0,
            "total_conversations": 0,
            "total_messages": 0,
            "guest_messages": 0,
            "ai_messages": 0,
            "test_messages": 0,
            "production_messages": 0,
            "conversations_by_property": {},
            "messages_by_source": defaultdict(int),
            "ai_response_lengths": [],
            "conversation_lengths": [],
            "conversations_with_errors": [],
            "recent_activity": defaultdict(int),
            "properties_details": [],
            "gioviAiChatDataset_count": 0,
            "gioviAiChatDataset_details": [],
        }

    def analyze_all_conversations(self) -> Dict[str, Any]:
        """Scarica e analizza tutte le conversations."""
        print("🔍 Inizio analisi conversations da Firestore...")
        print()

        # 1. Scarica tutte le properties
        print("📦 Scaricamento properties...")
        properties_ref = self.client.collection("properties")
        properties = list(properties_ref.stream())
        self.stats["total_properties"] = len(properties)
        print(f"   Trovate {len(properties)} properties")
        print()

        # 2. Per ogni property, analizza le conversations
        for prop_doc in properties:
            property_id = prop_doc.id
            property_data = prop_doc.to_dict()
            property_name = property_data.get("name", "N/A")

            print(f"🏠 Analisi property: {property_name} ({property_id})")

            # Controlla se ci sono conversations
            # In Firestore, documenti con solo subcollections (senza campi) potrebbero
            # non essere visibili con .stream(). Usiamo list_collections() per trovarli.
            property_ref = (
                self.client
                .collection("properties")
                .document(property_id)
            )
            
            conversations = []
            try:
                # Metodo 1: Prova con stream() (per documenti con campi)
                conversations_ref = property_ref.collection("conversations")
                conversations = list(conversations_ref.stream())
                print(f"   🔍 Trovate {len(conversations)} conversations (metodo stream)")
                
                # Metodo 2: Se non trova nulla, prova a listare le subcollections
                # Questo trova anche documenti vuoti (solo subcollections)
                if not conversations:
                    print(f"   🔍 Tentativo con list_collections() per trovare documenti vuoti...")
                    # Ottieni tutte le subcollections del documento property
                    subcollections = list(property_ref.collections())
                    for subcol in subcollections:
                        if subcol.id == "conversations":
                            # Lista tutti i documenti nella subcollection conversations
                            # Anche se sono vuoti (solo subcollections)
                            conv_docs = list(subcol.stream())
                            if conv_docs:
                                conversations = conv_docs
                                print(f"   ✅ Trovate {len(conversations)} conversations (metodo list_collections)")
                            else:
                                # Se stream() non trova nulla, prova a cercare le subcollections
                                # dei documenti nella collection conversations
                                # Non possiamo enumerare documenti completamente vuoti,
                                # ma possiamo provare a cercare i messaggi direttamente
                                print(f"   🔍 Tentativo ricerca diretta messaggi...")
                                # Prova a cercare messaggi usando una query collection group
                                # che attraversa tutte le subcollections messages
                                try:
                                    # Query collection group per trovare tutti i messaggi
                                    # sotto properties/{propertyId}/conversations/*/messages
                                    messages_query = self.client.collection_group("messages")
                                    # Filtra per property_id usando un campo se disponibile
                                    # Altrimenti dobbiamo iterare su tutte le properties
                                    all_messages = list(messages_query.stream())
                                    
                                    # Raggruppa per conversation (client_id)
                                    conversations_dict = {}
                                    for msg_doc in all_messages:
                                        # Il path sarà: properties/{propertyId}/conversations/{clientId}/messages/{msgId}
                                        path_parts = msg_doc.reference.path.split("/")
                                        if len(path_parts) >= 5 and path_parts[0] == "properties" and path_parts[1] == property_id:
                                            client_id = path_parts[3]
                                            if client_id not in conversations_dict:
                                                # Crea un documento fittizio per questa conversation
                                                conversations_dict[client_id] = type('obj', (object,), {
                                                    'id': client_id,
                                                    'reference': self.client.collection("properties").document(property_id).collection("conversations").document(client_id)
                                                })()
                                    if conversations_dict:
                                        conversations = list(conversations_dict.values())
                                        print(f"   ✅ Trovate {len(conversations)} conversations (metodo collection_group)")
                                except Exception as e:
                                    print(f"   ⚠️  Errore ricerca collection_group: {e}")
            except Exception as e:
                print(f"   ⚠️  Errore nel recupero conversations: {e}")
                conversations = []
            
            if not conversations:
                print(f"   ⚠️  Nessuna conversation trovata")
                print()
                continue

            self.stats["properties_with_conversations"] += 1
            self.stats["total_conversations"] += len(conversations)

            property_stats = {
                "property_id": property_id,
                "property_name": property_name,
                "conversations_count": len(conversations),
                "total_messages": 0,
                "guest_messages": 0,
                "ai_messages": 0,
                "test_messages": 0,
                "production_messages": 0,
                "conversations": [],
            }

            # 3. Per ogni conversation, analizza i messaggi
            for conv_doc in conversations:
                client_id = conv_doc.id
                try:
                    messages_ref = conv_doc.reference.collection("messages")
                    # Prova prima senza order_by per vedere se ci sono messaggi
                    messages = list(messages_ref.stream())
                    # Se ci sono messaggi, riordina per timestamp
                    if messages:
                        try:
                            messages = list(messages_ref.order_by("timestamp").stream())
                        except Exception:
                            # Se order_by fallisce, usa i messaggi già recuperati
                            pass
                except Exception as e:
                    print(f"   ⚠️  Errore recupero messaggi per client {client_id}: {e}")
                    messages = []

                if not messages:
                    print(f"   ⚠️  Conversation {client_id} senza messaggi")
                    continue
                
                print(f"   ✅ Client {client_id}: {len(messages)} messaggi")

                conversation_data = {
                    "client_id": client_id,
                    "messages_count": len(messages),
                    "guest_messages": 0,
                    "ai_messages": 0,
                    "test_messages": 0,
                    "sources": [],
                    "has_errors": False,
                    "first_message": None,
                    "last_message": None,
                    "ai_response_lengths": [],
                }

                # Analizza ogni messaggio
                for msg_doc in messages:
                    msg_data = msg_doc.to_dict()
                    sender = msg_data.get("sender", "unknown")
                    text = msg_data.get("text", "")
                    timestamp = msg_data.get("timestamp")
                    source = msg_data.get("source", "unknown")
                    is_test = msg_data.get("isTest", False)

                    # Statistiche globali
                    self.stats["total_messages"] += 1
                    property_stats["total_messages"] += 1

                    if is_test:
                        self.stats["test_messages"] += 1
                        property_stats["test_messages"] += 1
                        conversation_data["test_messages"] += 1
                    else:
                        self.stats["production_messages"] += 1
                        property_stats["production_messages"] += 1

                    if sender == "guest":
                        self.stats["guest_messages"] += 1
                        property_stats["guest_messages"] += 1
                        conversation_data["guest_messages"] += 1
                    elif sender == "host_ai":
                        self.stats["ai_messages"] += 1
                        property_stats["ai_messages"] += 1
                        conversation_data["ai_messages"] += 1
                        # Analizza lunghezza risposta AI
                        text_length = len(text)
                        self.stats["ai_response_lengths"].append(text_length)
                        conversation_data["ai_response_lengths"].append(text_length)

                    # Source
                    self.stats["messages_by_source"][source] += 1
                    if source not in conversation_data["sources"]:
                        conversation_data["sources"].append(source)

                    # Timestamp
                    if timestamp:
                        if isinstance(timestamp, datetime):
                            msg_date = timestamp
                        else:
                            # Se è un Timestamp di Firestore, convertilo
                            if hasattr(timestamp, "timestamp"):
                                msg_date = datetime.fromtimestamp(timestamp.timestamp())
                            elif hasattr(timestamp, "seconds"):
                                # Firestore Timestamp
                                msg_date = datetime.fromtimestamp(timestamp.seconds)
                            else:
                                # Prova a convertire direttamente
                                try:
                                    from google.cloud.firestore import Timestamp as FirestoreTimestamp
                                    if isinstance(timestamp, FirestoreTimestamp):
                                        msg_date = timestamp.to_datetime()
                                    else:
                                        msg_date = datetime.fromtimestamp(float(timestamp))
                                except:
                                    continue  # Salta questo messaggio se non riusciamo a convertire

                        # Normalizza timezone per il confronto (rimuovi timezone info)
                        if msg_date.tzinfo is not None:
                            # Se è aware, convertilo a naive
                            msg_date = msg_date.replace(tzinfo=None)
                        
                        now = datetime.now()  # Sempre naive
                        
                        # Conta messaggi per giorno (ultimi 30 giorni)
                        days_ago = (now - msg_date).days
                        if days_ago <= 30:
                            date_str = msg_date.strftime("%Y-%m-%d")
                            self.stats["recent_activity"][date_str] += 1

                        # Primo e ultimo messaggio
                        if conversation_data["first_message"] is None:
                            conversation_data["first_message"] = msg_date
                        conversation_data["last_message"] = msg_date

                    # Controlla errori
                    if "error" in msg_data or "processingError" in msg_data:
                        conversation_data["has_errors"] = True
                        self.stats["conversations_with_errors"].append({
                            "property_id": property_id,
                            "property_name": property_name,
                            "client_id": client_id,
                            "error": msg_data.get("error") or msg_data.get("processingError"),
                        })

                # Aggiungi lunghezza conversazione
                self.stats["conversation_lengths"].append(len(messages))
                conversation_data["conversation_length"] = len(messages)

                property_stats["conversations"].append(conversation_data)

            # Salva statistiche property
            self.stats["conversations_by_property"][property_id] = {
                "name": property_name,
                "count": len(conversations),
            }
            self.stats["properties_details"].append(property_stats)

            print(f"   ✅ {len(conversations)} conversations, {property_stats['total_messages']} messaggi totali")
            print()

        # 4. Analizza anche gioviAiChatDataset (collection root per log AI)
        print("📊 Analisi gioviAiChatDataset...")
        giovi_dataset_ref = self.client.collection("gioviAiChatDataset")
        giovi_docs = list(giovi_dataset_ref.stream())
        self.stats["gioviAiChatDataset_count"] = len(giovi_docs)
        print(f"   Trovati {len(giovi_docs)} record in gioviAiChatDataset")
        
        for doc in giovi_docs:
            data = doc.to_dict()
            detail = {
                "datasetId": doc.id,
                "propertyId": data.get("propertyId"),
                "userId": data.get("userId"),
                "hostId": data.get("hostId"),
                "channel": data.get("channel"),
                "timestamp": data.get("timestamp"),
                "wasBlocked": data.get("wasBlocked", False),
                "blockReason": data.get("blockReason"),
                "processingError": data.get("processingError"),
                "toolCallPublished": data.get("toolCallPublished", False),
                "userMessage": data.get("userMessage"),
                "aiResponse": data.get("aiResponse"),
            }
            
            # Analizza lunghezza risposta AI
            if detail["aiResponse"]:
                self.stats["ai_response_lengths"].append(len(detail["aiResponse"]))
            
            # Conta messaggi
            if detail["userMessage"]:
                self.stats["guest_messages"] += 1
            if detail["aiResponse"]:
                self.stats["ai_messages"] += 1
            self.stats["total_messages"] += 1
            
            # Controlla errori
            if detail["processingError"]:
                self.stats["conversations_with_errors"].append({
                    "property_id": detail["propertyId"],
                    "property_name": "N/A",
                    "client_id": detail["userId"],
                    "error": detail["processingError"],
                    "source": "gioviAiChatDataset",
                })
            
            self.stats["gioviAiChatDataset_details"].append(detail)
        
        if giovi_docs:
            print(f"   ✅ Analizzati {len(giovi_docs)} record")
        print()

        return self.stats

    def generate_report(self, output_path: Path) -> None:
        """Genera un report Markdown con l'analisi."""
        stats = self.stats

        # Calcola statistiche derivate
        avg_ai_response_length = (
            sum(stats["ai_response_lengths"]) / len(stats["ai_response_lengths"])
            if stats["ai_response_lengths"]
            else 0
        )
        avg_conversation_length = (
            sum(stats["conversation_lengths"]) / len(stats["conversation_lengths"])
            if stats["conversation_lengths"]
            else 0
        )
        max_conversation_length = max(stats["conversation_lengths"]) if stats["conversation_lengths"] else 0

        # Top properties per numero di conversations
        top_properties = sorted(
            stats["conversations_by_property"].items(),
            key=lambda x: x[1]["count"],
            reverse=True
        )[:10]

        # Distribuzione lunghezza conversazioni
        conv_length_distribution = defaultdict(int)
        for length in stats["conversation_lengths"]:
            if length == 1:
                conv_length_distribution["1 messaggio"] += 1
            elif length <= 5:
                conv_length_distribution["2-5 messaggi"] += 1
            elif length <= 10:
                conv_length_distribution["6-10 messaggi"] += 1
            elif length <= 20:
                conv_length_distribution["11-20 messaggi"] += 1
            else:
                conv_length_distribution[">20 messaggi"] += 1

        # Genera report
        report_lines = [
            "# Analisi Conversations AI - Report Completo",
            "",
            f"**Data analisi**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "---",
            "",
            "## 📊 Statistiche Generali",
            "",
            "### Overview",
            f"- **Properties totali**: {stats['total_properties']}",
            f"- **Properties con conversations**: {stats['properties_with_conversations']}",
            f"- **Conversations totali**: {stats['total_conversations']}",
            f"- **Messaggi totali**: {stats['total_messages']}",
            "",
            "### Distribuzione Messaggi",
            f"- **Messaggi guest**: {stats['guest_messages']} ({stats['guest_messages']/max(stats['total_messages'], 1)*100:.1f}%)",
            f"- **Messaggi AI**: {stats['ai_messages']} ({stats['ai_messages']/max(stats['total_messages'], 1)*100:.1f}%)",
            f"- **Messaggi test**: {stats['test_messages']} ({stats['test_messages']/max(stats['total_messages'], 1)*100:.1f}%)",
            f"- **Messaggi produzione**: {stats['production_messages']} ({stats['production_messages']/max(stats['total_messages'], 1)*100:.1f}%)",
            "",
            "---",
            "",
            "## 🤖 Comportamento AI",
            "",
            "### Lunghezza Risposte AI",
            f"- **Lunghezza media risposta**: {avg_ai_response_length:.0f} caratteri",
            f"- **Lunghezza minima**: {min(stats['ai_response_lengths']) if stats['ai_response_lengths'] else 0} caratteri",
            f"- **Lunghezza massima**: {max(stats['ai_response_lengths']) if stats['ai_response_lengths'] else 0} caratteri",
            "",
            "### Pattern Conversazioni",
            f"- **Lunghezza media conversazione**: {avg_conversation_length:.1f} messaggi",
            f"- **Conversazione più lunga**: {max_conversation_length} messaggi",
            "",
            "### Distribuzione Lunghezza Conversazioni",
        ]

        for category, count in sorted(conv_length_distribution.items()):
            percentage = (count / len(stats['conversation_lengths']) * 100) if stats['conversation_lengths'] else 0
            report_lines.append(f"- **{category}**: {count} ({percentage:.1f}%)")

        report_lines.extend([
            "",
            "---",
            "",
            "## sources Messaggi",
            "",
        ])

        for source, count in sorted(stats["messages_by_source"].items(), key=lambda x: x[1], reverse=True):
            percentage = (count / stats['total_messages'] * 100) if stats['total_messages'] else 0
            report_lines.append(f"- **{source}**: {count} messaggi ({percentage:.1f}%)")

        report_lines.extend([
            "",
            "---",
            "",
            "## 🏠 Top Properties per Conversations",
            "",
        ])

        for i, (prop_id, prop_data) in enumerate(top_properties, 1):
            report_lines.append(f"{i}. **{prop_data['name']}** ({prop_id})")
            report_lines.append(f"   - {prop_data['count']} conversations")

        report_lines.extend([
            "",
            "---",
            "",
            "## 📅 Attività Recente (Ultimi 30 Giorni)",
            "",
        ])

        # Ordina per data
        recent_dates = sorted(stats["recent_activity"].items(), reverse=True)[:30]
        for date_str, count in recent_dates:
            report_lines.append(f"- **{date_str}**: {count} messaggi")

        report_lines.extend([
            "",
            "---",
            "",
            "## ⚠️ Conversazioni con Errori",
            "",
        ])

        if stats["conversations_with_errors"]:
            report_lines.append(f"Trovate **{len(stats['conversations_with_errors'])}** conversazioni con errori:")
            report_lines.append("")
            for error_info in stats["conversations_with_errors"][:20]:  # Mostra prime 20
                report_lines.append(f"- **{error_info['property_name']}** ({error_info['property_id']})")
                report_lines.append(f"  - Client: {error_info['client_id']}")
                report_lines.append(f"  - Errore: {error_info['error']}")
                report_lines.append("")
            if len(stats["conversations_with_errors"]) > 20:
                report_lines.append(f"*... e altre {len(stats['conversations_with_errors']) - 20} conversazioni con errori*")
        else:
            report_lines.append("✅ Nessuna conversazione con errori rilevati")

        report_lines.extend([
            "",
            "---",
            "",
            "## 📋 Dettaglio per Property",
            "",
        ])

        # Dettaglio per ogni property
        for prop_detail in sorted(
            stats["properties_details"],
            key=lambda x: x["conversations_count"],
            reverse=True
        ):
            report_lines.append(f"### {prop_detail['property_name']} ({prop_detail['property_id']})")
            report_lines.append("")
            report_lines.append(f"- **Conversations**: {prop_detail['conversations_count']}")
            report_lines.append(f"- **Messaggi totali**: {prop_detail['total_messages']}")
            report_lines.append(f"- **Messaggi guest**: {prop_detail['guest_messages']}")
            report_lines.append(f"- **Messaggi AI**: {prop_detail['ai_messages']}")
            report_lines.append(f"- **Messaggi test**: {prop_detail['test_messages']}")
            report_lines.append(f"- **Messaggi produzione**: {prop_detail['production_messages']}")
            report_lines.append("")

            # Top conversations per questa property
            top_conv = sorted(
                prop_detail["conversations"],
                key=lambda x: x["messages_count"],
                reverse=True
            )[:5]

            if top_conv:
                report_lines.append("**Top 5 conversations per lunghezza:**")
                report_lines.append("")
                for conv in top_conv:
                    report_lines.append(f"- Client `{conv['client_id']}`: {conv['messages_count']} messaggi")
                    report_lines.append(f"  - Guest: {conv['guest_messages']}, AI: {conv['ai_messages']}")
                    if conv['ai_response_lengths']:
                        avg_len = sum(conv['ai_response_lengths']) / len(conv['ai_response_lengths'])
                        report_lines.append(f"  - Lunghezza media risposta AI: {avg_len:.0f} caratteri")
                    if conv['has_errors']:
                        report_lines.append(f"  - ⚠️ Contiene errori")
                    report_lines.append("")

            report_lines.append("---")
            report_lines.append("")

        # Aggiungi sezione gioviAiChatDataset se presente
        if stats.get("gioviAiChatDataset_count", 0) > 0:
            report_lines.extend([
                "",
                "## 📊 Dati da gioviAiChatDataset",
                "",
                f"Trovati **{stats['gioviAiChatDataset_count']}** record nella collection `gioviAiChatDataset`.",
                "",
                "Questa collection contiene i log delle conversazioni AI salvate direttamente.",
                "",
            ])

            # Statistiche gioviAiChatDataset
            if stats.get("gioviAiChatDataset_details"):
                report_lines.append("### Statistiche gioviAiChatDataset")
                report_lines.append("")
                
                # Raggruppa per property
                by_property = defaultdict(lambda: {"count": 0, "with_errors": 0, "blocked": 0})
                for detail in stats["gioviAiChatDataset_details"]:
                    prop_id = detail.get("propertyId", "unknown")
                    by_property[prop_id]["count"] += 1
                    if detail.get("wasBlocked"):
                        by_property[prop_id]["blocked"] += 1
                    if detail.get("processingError"):
                        by_property[prop_id]["with_errors"] += 1

                report_lines.append("**Per property:**")
                report_lines.append("")
                for prop_id, data in sorted(by_property.items(), key=lambda x: x[1]["count"], reverse=True):
                    report_lines.append(f"- Property `{prop_id}`: {data['count']} record")
                    if data["with_errors"] > 0:
                        report_lines.append(f"  - ⚠️ {data['with_errors']} con errori")
                    if data["blocked"] > 0:
                        report_lines.append(f"  - 🚫 {data['blocked']} bloccati")
                    report_lines.append("")

        # Salva report
        try:
            report_content = "\n".join(report_lines)
            output_path.write_text(report_content, encoding="utf-8")
            print(f"✅ Report salvato in: {output_path}")
            print(f"   Dimensione report: {len(report_content)} caratteri, {len(report_lines)} righe")
        except Exception as e:
            print(f"❌ Errore salvataggio report: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()


def main():
    """Funzione principale."""
    analyzer = ConversationAnalyzer()
    stats = analyzer.analyze_all_conversations()

    # Genera report
    script_dir = Path(__file__).parent
    output_path = script_dir / "ANALISI_CONVERSATIONS_AI.md"
    analyzer.generate_report(output_path)

    print()
    print("=" * 60)
    print("📊 RIEPILOGO ANALISI")
    print("=" * 60)
    print(f"Properties analizzate: {stats['total_properties']}")
    print(f"Properties con conversations: {stats['properties_with_conversations']}")
    print(f"Conversations totali: {stats['total_conversations']}")
    print(f"Messaggi totali: {stats['total_messages']}")
    print(f"Messaggi AI: {stats['ai_messages']}")
    print(f"Messaggi guest: {stats['guest_messages']}")
    print(f"Conversations con errori: {len(stats['conversations_with_errors'])}")
    print()
    print(f"✅ Report completo salvato in: {output_path}")


if __name__ == "__main__":
    main()

